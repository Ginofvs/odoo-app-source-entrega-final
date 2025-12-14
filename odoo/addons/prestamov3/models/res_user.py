from odoo import models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'

    x_role = fields.Char(string='Rol del Usuario')
