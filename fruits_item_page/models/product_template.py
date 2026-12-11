from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    fruits_published = fields.Boolean(
        string='Show on Fruits Page', copy=False,
        help='Show this product on the website fruits page.')
    fruits_category_id = fields.Many2one('fruits.category', string='Fruits Page Category', index=True)
    fruits_unit_label = fields.Char(
        string='Sale Unit Label', translate=True,
        help='Text shown under the product name, e.g. "1 kg", "Box (5 kg)", "Bunch".')
    fruits_compare_price = fields.Float(
        string='Old Price', digits='Product Price',
        help='If higher than the sales price, it is shown struck through with a discount badge.')
    fruits_description = fields.Text(string='Fruits Page Description', translate=True)

    def _fruits_stock_info(self):
        """Return (in_stock, qty) for the website. Non-storable products are
        considered always available (qty None)."""
        self.ensure_one()
        variant = self.product_variant_id
        if not variant:
            return False, 0.0
        if not self.is_storable:
            return True, None
        qty = variant.sudo().qty_available
        return qty > 0, qty
