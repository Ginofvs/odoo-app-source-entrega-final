from datetime import datetime
from odoo import api, models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    labor_center = fields.Char(string="Centro Laboral")
    labor_address = fields.Char(string="Dirección")
    labor_reference = fields.Char(string="Referencia")
    labor_province  = fields.Many2one(
        'mi_modulo.labor_province', string="Provincia Laboral",
    )
    labor_district  = fields.Many2one(
        'mi_modulo.labor_district', string="Distrito Laboral",
        domain="[('province_id','=', labor_province)]",
    )
    labor_position = fields.Char(string="Puesto / Cargo")
    birth_date = fields.Date(string="Fecha de Nacimiento")

    @api.model
    def send_birthday_notifications(self):
        
        contacts = self.search([('birth_date', '!=', False)])
        channel = self._get_or_create_alert_channel()
        for contact in contacts:
           
                channel.message_post(
                    body=f"Hoy es el cumpleaños de {contact.name}! 🎉", 
                    author_id=self.env.ref('base.partner_root').id,
                    subject='¡Feliz cumpleaños!',
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                )

    def _get_or_create_alert_channel(self):
        channel = self.env['discuss.channel'].search([('name', '=', 'Recordatorios de cumpleaños')], limit=1)
        if not channel:
            channel = self.env['discuss.channel'].create({
                'name': 'Recordatorios de cumpleaños',
                'channel_type': 'channel',  # Tipo de canal estándar
            })
        return channel
    
class LaborProvince(models.Model):
    _name = 'mi_modulo.labor_province'
    _description = 'Provincia'

    name = fields.Char(string="Nombre de la Provincia", required=True)
    code = fields.Char(string="Código", help="Código opcional de la provincia")
    district_ids = fields.One2many(
        'mi_modulo.labor_district', 'province_id',
        string="Distritos"
    )

class LaborDistrict(models.Model):
    _name = 'mi_modulo.labor_district'
    _description = 'Distrito'

    name = fields.Char(string="Nombre del Distrito", required=True)
    code = fields.Char(string="Código", help="Código opcional del distrito")
    province_id = fields.Many2one(
        'mi_modulo.labor_province', string="Provincia",
        ondelete='cascade',
        required=True,
    )