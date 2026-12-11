from datetime import timedelta

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    fruits_web_order = fields.Boolean(string='Fruits Page Order', readonly=True, copy=False)
    fruits_delivery_address = fields.Text(string='Delivery Address (web)', readonly=True, copy=False)
    fruits_whatsapp_message = fields.Text(string='WhatsApp Message', readonly=True, copy=False)
    fruits_whatsapp_status = fields.Selection([
        ('link', 'Sent via WhatsApp link'),
        ('api_sent', 'Sent via WhatsApp API'),
        ('api_failed', 'WhatsApp API failed'),
    ], string='WhatsApp Status', readonly=True, copy=False)

    # ------------------------------------------------------------------
    # Demo data
    # ------------------------------------------------------------------
    def _fruits_demo_whatsapp_message(self):
        self.ensure_one()
        lines = '\n'.join(
            '- %s x %s %s = %s' % (
                line.product_id.name, line.product_uom_qty, line.product_uom.name,
                round(line.price_total, 2))
            for line in self.order_line)
        return (
            'New order %(name)s\n%(lines)s\nTotal: %(total)s %(cur)s\n'
            'Customer: %(partner)s (%(phone)s)\nAddress: %(addr)s' % {
                'name': self.name, 'lines': lines, 'total': round(self.amount_total, 2),
                'cur': self.currency_id.name, 'partner': self.partner_id.name,
                'phone': self.partner_id.phone or '', 'addr': self.fruits_delivery_address or '',
            })

    @api.model
    def _fruits_demo_process(self, specs):
        """Bring demo orders to a realistic state.

        ``specs`` is a list of ``(order_id, stage, days_ago)`` where stage is one of
        ``cart`` (abandoned cart, stays a quotation), ``confirmed``, ``delivered``,
        ``invoiced``, ``paid`` or ``cancel``. Called from data/fruits_demo.xml only.
        """
        stages = ['cart', 'confirmed', 'delivered', 'invoiced', 'paid']
        now = fields.Datetime.now()
        for order_id, stage, days_ago in specs:
            order = self.browse(order_id)
            when = now - timedelta(days=days_ago, hours=(order_id * 7) % 10)
            if stage == 'cancel':
                order._action_cancel()
                order.write({'date_order': when})
                continue
            level = stages.index(stage)
            if level >= 1:
                order.action_confirm()
                order.write({
                    'date_order': when,
                    'fruits_whatsapp_message': order._fruits_demo_whatsapp_message(),
                    'fruits_whatsapp_status': 'link',
                })
            else:
                order.write({'date_order': when})
            if level >= 2:
                for picking in order.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):
                    picking.action_assign()
                    for move in picking.move_ids:
                        move.quantity = move.product_uom_qty
                        move.picked = True
                    picking.with_context(skip_backorder=True, skip_sms=True).button_validate()
                    picking.date_done = when + timedelta(hours=3)
            if level >= 3:
                invoice = order._create_invoices()
                invoice.invoice_date = (when + timedelta(hours=4)).date()
                invoice.action_post()
                if level >= 4:
                    self.env['account.payment.register'].with_context(
                        active_model='account.move', active_ids=invoice.ids,
                    ).create({'payment_date': invoice.invoice_date}).action_create_payments()
        return True
