from odoo import http
from odoo.http import request

class ProductSnippetController(http.Controller):
    @http.route('/products/snippet', type='json', auth='public', website=True)
    def get_products(self):
        products = request.env['product.template'].sudo().search([('sale_ok','=',True)], limit=12)
        data=[]
        for product in products:
            qty=sum(product.product_variant_ids.mapped('qty_available'))
            data.append({
                'id': product.id,
                'name': product.name,
                'price': product.list_price,
                'qty': qty,
                'image_url': f'/web/image/product.template/{product.id}/image_512',
            })
        return data
