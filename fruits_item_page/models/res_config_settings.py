from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    fruits_whatsapp_number = fields.Char(
        string='WhatsApp Order Number', config_parameter='fruits_item_page.whatsapp_number',
        help='Number that receives orders, international format without + or spaces, e.g. 8801712345678')
    fruits_auto_confirm = fields.Boolean(
        string='Auto-confirm Web Orders', config_parameter='fruits_item_page.auto_confirm')
    fruits_api_enabled = fields.Boolean(
        string='Send via WhatsApp Cloud API', config_parameter='fruits_item_page.api_enabled')
    fruits_api_phone_id = fields.Char(
        string='Cloud API Phone Number ID', config_parameter='fruits_item_page.api_phone_id')
    fruits_api_token = fields.Char(
        string='Cloud API Access Token', config_parameter='fruits_item_page.api_token')
    fruits_hero_title = fields.Char(
        string='Page Title', config_parameter='fruits_item_page.hero_title')
    fruits_hero_subtitle = fields.Char(
        string='Page Subtitle', config_parameter='fruits_item_page.hero_subtitle')
    fruits_delivery_note = fields.Char(
        string='Top Bar Note', config_parameter='fruits_item_page.delivery_note')
