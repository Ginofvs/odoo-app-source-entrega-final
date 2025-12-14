from odoo import fields, models

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Campos para el aval
    aval_name = fields.Char(string="Nombre del Aval")
    aval_address = fields.Char(string="Dirección del Aval")
    aval_phone = fields.Char(string="Teléfono del Aval")
    aval_notes = fields.Text(string="Notas del Aval")
    
    aval_document_type = fields.Selection([
        ('dni', 'DNI'),
        ('ruc', 'RUC')
    ], string="Tipo de Documento")
    aval_document_number = fields.Char(string="Número de Documento")

    aval_district = fields.Many2one(
    comodel_name='l10n_pe.res.city.district',
    string="Distrito",
    )

    aval_province = fields.Many2one(
        comodel_name='res.country.state',
        string="Provincia",
        domain="[('country_id', '=', country_id)]"
    )
    aval_reference = fields.Char(string="Referencia")
