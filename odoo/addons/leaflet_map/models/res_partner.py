from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    partner_latitude = fields.Float(string='Latitude')
    partner_longitude = fields.Float(string='Longitude')
