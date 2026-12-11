import json

from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestFruitsPage(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].sudo().set_param('fruits_item_page.whatsapp_number', '+880 1712-345678')
        cls.env['ir.config_parameter'].sudo().set_param('fruits_item_page.auto_confirm', 'True')
        cat = cls.env.ref('fruits_item_page.category_fruits')
        vals = {'is_storable': True, 'fruits_published': True, 'sale_ok': True,
                'fruits_category_id': cat.id, 'taxes_id': [(5, 0, 0)]}
        cls.in_stock = cls.env['product.template'].create(dict(vals, name='Test Orange', list_price=100))
        cls.no_stock = cls.env['product.template'].create(dict(vals, name='Test Kiwi', list_price=50))
        cls.hidden = cls.env['product.template'].create(dict(vals, name='Test Hidden', list_price=10, fruits_published=False))
        cls.env['stock.quant']._update_available_quantity(
            cls.in_stock.product_variant_id, cls.env.ref('stock.stock_location_stock'), 10)

    def _json(self, url, params):
        res = self.url_open(url, data=json.dumps({'jsonrpc': '2.0', 'params': params}),
                            headers={'Content-Type': 'application/json'})
        self.assertEqual(res.status_code, 200)
        return res.json()['result']

    def test_page_renders(self):
        res = self.url_open('/fruits')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Test Orange', res.text)
        self.assertIn('Test Kiwi', res.text)
        self.assertNotIn('Test Hidden', res.text)
        self.assertIn('Out of stock', res.text)
        self.assertIn('fip-wa-card', res.text)
        self.assertIn('https://wa.me/8801712345678?text=', res.text)

    def test_product_info(self):
        data = self._json('/fruits/product/%s' % self.in_stock.id, {})
        self.assertTrue(data['in_stock'])
        self.assertEqual(data['qty_available'], 10)
        self.assertEqual(data['price'], 100)
        self.assertIn('Test%20Orange', data['whatsapp_url'])
        data = self._json('/fruits/product/%s' % self.no_stock.id, {})
        self.assertFalse(data['in_stock'])
        data = self._json('/fruits/product/%s' % self.hidden.id, {})
        self.assertIn('error', data)

    def test_order_flow(self):
        res = self._json('/fruits/order', {
            'name': 'Web Customer', 'phone': '01700000000', 'address': 'Dhaka',
            'lines': [{'product_id': self.in_stock.id, 'qty': 4}],
        })
        self.assertTrue(res.get('ok'), res)
        self.assertTrue(res['whatsapp_url'].startswith('https://wa.me/8801712345678?text='))
        order = self.env['sale.order'].search([('name', '=', res['order_name'])])
        self.assertTrue(order.fruits_web_order)
        self.assertEqual(order.state, 'sale')
        self.assertEqual(order.amount_total, 400)
        self.assertEqual(order.partner_id.phone, '01700000000')
        self.assertIn('Test Orange', order.fruits_whatsapp_message)
        self.assertTrue(order.picking_ids)

    def test_order_stock_checks(self):
        base = {'name': 'Web Customer', 'phone': '01700000000', 'address': 'Dhaka'}
        res = self._json('/fruits/order', dict(base, lines=[{'product_id': self.no_stock.id, 'qty': 1}]))
        self.assertTrue(res.get('stock_error'))
        res = self._json('/fruits/order', dict(base, lines=[{'product_id': self.in_stock.id, 'qty': 11}]))
        self.assertTrue(res.get('stock_error'))
        res = self._json('/fruits/order', dict(base, lines=[{'product_id': self.hidden.id, 'qty': 1}]))
        self.assertIn('error', res)
        res = self._json('/fruits/order', dict(base, phone='abc', lines=[{'product_id': self.in_stock.id, 'qty': 1}]))
        self.assertIn('error', res)
        self.assertFalse(self.env['sale.order'].search([('fruits_web_order', '=', True), ('partner_id.phone', '=', '01700000000')]))
