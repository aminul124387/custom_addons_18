import logging
import re
from urllib.parse import quote

import requests

from odoo import _, http
from odoo.http import request
from odoo.tools import format_amount, float_compare, plaintext2html

_logger = logging.getLogger(__name__)

MAX_LINES = 100
MAX_QTY = 10000
PHONE_RE = re.compile(r'^\+?[0-9][0-9\s\-()]{5,19}$')


class FruitsItemPage(http.Controller):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _icp(self, key, default=''):
        return request.env['ir.config_parameter'].sudo().get_param('fruits_item_page.%s' % key, default) or default

    def _currency(self):
        return request.website.company_id.currency_id or request.env.company.currency_id

    def _product_domain(self):
        company = request.website.company_id
        return [
            ('fruits_published', '=', True),
            ('sale_ok', '=', True),
            ('active', '=', True),
            ('company_id', 'in', (False, company.id)),
        ]

    def _get_product(self, tmpl_id):
        try:
            tmpl_id = int(tmpl_id)
        except (TypeError, ValueError):
            return request.env['product.template']
        return request.env['product.template'].sudo().search(
            self._product_domain() + [('id', '=', tmpl_id)], limit=1)

    def _price_with_tax(self, tmpl, amount):
        """Price shown to the customer, taxes included, so the page total
        matches the total of the sales order created in Odoo."""
        company = request.website.company_id
        taxes = tmpl.taxes_id.filtered(lambda t: t.company_id in company.parent_ids)
        if not taxes:
            return amount
        res = taxes.compute_all(amount, currency=self._currency(), quantity=1.0,
                                product=tmpl.product_variant_id)
        return res['total_included']

    def _product_data(self, tmpl):
        currency = self._currency()
        in_stock, qty = tmpl._fruits_stock_info()
        price = self._price_with_tax(tmpl, tmpl.list_price)
        compare = self._price_with_tax(tmpl, tmpl.fruits_compare_price) if tmpl.fruits_compare_price else 0.0
        has_discount = float_compare(compare, price, precision_digits=currency.decimal_places) > 0
        return {
            'id': tmpl.id,
            'name': tmpl.name,
            'unit': tmpl.fruits_unit_label or tmpl.uom_id.name,
            'uom': tmpl.uom_id.name,
            'category_id': tmpl.fruits_category_id.id or 0,
            'category': tmpl.fruits_category_id.name or '',
            'description': tmpl.fruits_description or tmpl.description_sale or '',
            'price': price,
            'price_fmt': format_amount(request.env, price, currency),
            'compare_price': compare if has_discount else 0.0,
            'compare_price_fmt': format_amount(request.env, compare, currency) if has_discount else '',
            'discount_pct': int(round((compare - price) * 100 / compare)) if has_discount and compare else 0,
            'in_stock': in_stock,
            'qty_available': qty,
            'track_stock': qty is not None,
            'image_url': '/fruits/image/%s' % tmpl.id,
            'whatsapp_url': self._whatsapp_link(_(
                'Hello! I want to order:\n%(name)s (%(unit)s)\nPrice: %(price)s',
                name=tmpl.name, unit=tmpl.fruits_unit_label or tmpl.uom_id.name,
                price=format_amount(request.env, price, currency))),
        }

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    @http.route('/fruits', type='http', auth='public', website=True, sitemap=True)
    def fruits_page(self, **kw):
        products = request.env['product.template'].sudo().search(
            self._product_domain(), order='fruits_category_id, name')
        categories = request.env['fruits.category'].sudo().search([])
        product_data = [self._product_data(p) for p in products]
        counts = {}
        for p in product_data:
            counts[p['category_id']] = counts.get(p['category_id'], 0) + 1
        currency = self._currency()
        return request.render('fruits_item_page.fruits_page', {
            'products': product_data,
            'categories': [c for c in categories if counts.get(c.id)],
            'category_counts': counts,
            'currency': currency,
            'hero_title': self._icp('hero_title', 'Fresh Fruits & Vegetables'),
            'hero_subtitle': self._icp('hero_subtitle'),
            'delivery_note': self._icp('delivery_note'),
            'whatsapp_number': self._clean_number(self._icp('whatsapp_number')),
            'whatsapp_chat_url': self._whatsapp_link(
                _('Hello! I would like to order fresh fruits & vegetables.')),
            'partner': request.env.user.partner_id if not request.env.user._is_public() else False,
        })

    @http.route('/fruits/image/<int:tmpl_id>', type='http', auth='public', website=True, sitemap=False)
    def fruits_image(self, tmpl_id, **kw):
        tmpl = self._get_product(tmpl_id)
        if tmpl and tmpl.image_512:
            stream = request.env['ir.binary']._get_image_stream_from(tmpl, 'image_512')
        else:
            stream = request.env['ir.binary']._get_image_stream_from(
                request.env['product.template'].sudo().browse(), 'image_512',
                placeholder='product/static/img/placeholder_thumbnail.png')
        return stream.get_response(max_age=3600)

    # ------------------------------------------------------------------
    # JSON API
    # ------------------------------------------------------------------
    @http.route('/fruits/product/<int:tmpl_id>', type='json', auth='public', website=True)
    def fruits_product(self, tmpl_id, **kw):
        tmpl = self._get_product(tmpl_id)
        if not tmpl:
            return {'error': _('This product is not available.')}
        return self._product_data(tmpl)

    @http.route('/fruits/stock', type='json', auth='public', website=True)
    def fruits_stock(self, product_ids=None, **kw):
        result = {}
        for pid in (product_ids or [])[:MAX_LINES]:
            tmpl = self._get_product(pid)
            if tmpl:
                result[str(tmpl.id)] = self._product_data(tmpl)
        return result

    @http.route('/fruits/order', type='json', auth='public', website=True)
    def fruits_order(self, name=None, phone=None, address=None, note=None, lines=None, **kw):
        name = (name or '').strip()[:128]
        phone = (phone or '').strip()[:32]
        address = (address or '').strip()[:1000]
        note = (note or '').strip()[:1000]

        if not name:
            return {'error': _('Please enter your name.')}
        if not phone or not PHONE_RE.match(phone):
            return {'error': _('Please enter a valid phone number.')}
        if not address:
            return {'error': _('Please enter your delivery address.')}
        if not lines or not isinstance(lines, list) or len(lines) > MAX_LINES:
            return {'error': _('Your cart is empty.')}

        # Validate products, quantities and stock (server side, never trust the browser)
        order_lines = []
        problems = []
        merged = {}
        for line in lines:
            if not isinstance(line, dict):
                continue
            try:
                qty = float(line.get('qty') or 0)
            except (TypeError, ValueError):
                qty = 0
            tmpl = self._get_product(line.get('product_id'))
            if not tmpl or qty <= 0 or qty > MAX_QTY:
                problems.append(_('Invalid product or quantity in cart.'))
                continue
            merged[tmpl] = merged.get(tmpl, 0) + qty
        for tmpl, qty in merged.items():
            in_stock, available = tmpl._fruits_stock_info()
            if not in_stock:
                problems.append(_('%s is out of stock.', tmpl.name))
            elif available is not None and qty > available:
                problems.append(_('Only %(qty)s %(uom)s of %(name)s available.',
                                  qty=round(available, 2), uom=tmpl.uom_id.name, name=tmpl.name))
            else:
                order_lines.append((tmpl, qty))
        if problems or not order_lines:
            return {'error': '\n'.join(problems) or _('Your cart is empty.'), 'stock_error': True}

        env = request.env
        website = request.website
        company = website.company_id

        # Customer
        if not env.user._is_public():
            partner = env.user.partner_id
        else:
            Partner = env['res.partner'].sudo()
            partner = Partner.search([('phone', '=', phone), ('name', '=ilike', name)], limit=1)
            if not partner:
                partner = Partner.create({
                    'name': name,
                    'phone': phone,
                    'street': address[:128],
                    'company_id': False,
                })

        SaleOrder = env['sale.order'].sudo().with_company(company)
        order = SaleOrder.create({
            'partner_id': partner.id,
            'company_id': company.id,
            'fruits_web_order': True,
            'fruits_delivery_address': address,
            'note': note,
            'client_order_ref': _('Web: %s', phone),
            'order_line': [(0, 0, {
                'product_id': tmpl.product_variant_id.id,
                'product_uom_qty': qty,
                'price_unit': tmpl.list_price,
            }) for tmpl, qty in order_lines],
        })
        if self._icp('auto_confirm') in ('True', '1'):
            order.action_confirm()

        message = self._build_message(order, name, phone, address, note)
        order.fruits_whatsapp_message = message
        number = self._clean_number(self._icp('whatsapp_number'))
        whatsapp_url = 'https://wa.me/%s?text=%s' % (number, quote(message)) if number else False
        status = 'link' if whatsapp_url else False
        if number and self._icp('api_enabled') in ('True', '1'):
            status = 'api_sent' if self._send_cloud_api(number, message) else 'api_failed'
        order.fruits_whatsapp_status = status
        order.message_post(body=plaintext2html(_('Order placed from the website fruits page.') + '\n\n' + message))

        return {
            'ok': True,
            'order_name': order.name,
            'amount_total': format_amount(env, order.amount_total, order.currency_id),
            'state': order.state,
            'whatsapp_url': whatsapp_url if status != 'api_sent' else False,
        }

    # ------------------------------------------------------------------
    # WhatsApp
    # ------------------------------------------------------------------
    @staticmethod
    def _clean_number(number):
        return re.sub(r'\D', '', number or '')

    def _whatsapp_link(self, text):
        """wa.me link to the shop's WhatsApp number with a prefilled message."""
        number = self._clean_number(self._icp('whatsapp_number'))
        return 'https://wa.me/%s?text=%s' % (number, quote(text)) if number else False

    def _build_message(self, order, name, phone, address, note):
        currency = order.currency_id
        lines = [
            _('New Order: %s', order.name),
            _('Name: %s', name),
            _('Phone: %s', phone),
            _('Address: %s', address),
            '',
            _('Items:'),
        ]
        for i, line in enumerate(order.order_line.filtered(lambda l: not l.display_type), 1):
            lines.append('%s. %s x %s %s = %s' % (
                i, line.product_id.name, '%g' % round(line.product_uom_qty, 2), line.product_uom.name,
                format_amount(request.env, line.price_total, currency)))
        lines += ['', _('Total: %s', format_amount(request.env, order.amount_total, currency))]
        if note:
            lines.append(_('Note: %s', note))
        return '\n'.join(lines)

    def _send_cloud_api(self, number, message):
        phone_id = self._icp('api_phone_id')
        token = self._icp('api_token')
        if not phone_id or not token:
            _logger.warning('fruits_item_page: WhatsApp API enabled but not configured')
            return False
        try:
            resp = requests.post(
                'https://graph.facebook.com/v21.0/%s/messages' % phone_id,
                headers={'Authorization': 'Bearer %s' % token},
                json={
                    'messaging_product': 'whatsapp',
                    'to': number,
                    'type': 'text',
                    'text': {'preview_url': False, 'body': message[:4096]},
                },
                timeout=10,
            )
            if resp.status_code >= 300:
                _logger.warning('fruits_item_page: WhatsApp API error %s: %s', resp.status_code, resp.text[:500])
                return False
            return True
        except requests.RequestException as e:
            _logger.warning('fruits_item_page: WhatsApp API request failed: %s', e)
            return False
