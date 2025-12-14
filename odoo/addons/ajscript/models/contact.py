from odoo import models, fields

class AjsContact(models.Model):
    _name = 'ajs.contact'
    _description = 'AJS Contact'

    name = fields.Char()
    age = fields.Integer()
    latitude = fields.Float(string="Latitude")  # Nueva columna
    longitude = fields.Float(string="Longitude")  # Nueva columna
