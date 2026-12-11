from odoo import fields, models


class FruitsCategory(models.Model):
    _name = 'fruits.category'
    _description = 'Fruits Page Category'
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    image = fields.Image(max_width=256, max_height=256)
    product_ids = fields.One2many('product.template', 'fruits_category_id', string='Products')
    product_count = fields.Integer(compute='_compute_product_count')

    def _compute_product_count(self):
        data = self.env['product.template']._read_group(
            [('fruits_category_id', 'in', self.ids)], ['fruits_category_id'], ['__count'])
        counts = {cat.id: count for cat, count in data}
        for rec in self:
            rec.product_count = counts.get(rec.id, 0)
