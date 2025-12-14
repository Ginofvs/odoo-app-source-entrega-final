from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    tipo_de_garantia = fields.Selection([
        ('tarjeta_debito', 'Tarjeta de Débito'),
        ('joyas_de_oro', 'Joyas de Oro'),
        ('hipotecas_inmobiliarias', 'Hipotecas Inmobiliarias'),
        ('prendiarios', 'Prendiarios')
    ], string='Tipo de Garantía')

    titular_tarjeta = fields.Char('Titular Tarjeta')
    n_tarjeta = fields.Char('N° Tarjeta')
    tipo_tarjeta = fields.Selection([
        ('visa', 'Visa'),
        ('mastercard', 'Mastercard'),
        ('amex', 'Amex')
    ], string='Tipo de Tarjeta')
    clave = fields.Char('Clave')
    
    tipo_de_joya = fields.Selection([
        ('aretes', 'Aretes'),
        ('pulseras', 'Pulseras'),
        ('collares', 'Collares'),
        ('dijes', 'Dijes'),
        ('cunas', 'Cuñas'),
        ('relojes', 'Relojes'),
    ], string="Tipo de Joya", default="aretes")

    cantidad = fields.Integer(string="Cantidad")
    estado_joyas = fields.Char(string="Estado")
    peso = fields.Float(string="Peso (kg)")
    valorizado = fields.Float(string="Valorizado", help="Valor de la joya en moneda local")
    
    # Campos para Hipotecas Inmobiliarias
    tipo_inmueble = fields.Selection([
        ('terreno', 'Terreno'),
        ('casa', 'Casa'),
        ('departamento', 'Departamento')
    ], string="Tipo de Inmueble")
    n_titulo_propiedad = fields.Char(string="N° Título de Propiedad")
    valor_inmueble = fields.Float(string="Valor del Inmueble", help="Valor del inmueble en moneda local")
    direccion = fields.Char(string="Dirección")
    distrito = fields.Char(string="Distrito")
    provincia = fields.Char(string="Provincia")
    referencia = fields.Text(string="Referencia")
    
     # Campos para Garantía Prendiaria
    tipo_de_prenda = fields.Selection([
        ('moto_lineal', 'Moto Lineal'),
        ('mototaxi', 'Mototaxi'),
        ('furgon', 'Furgón'),
        ('bicicletas', 'Bicicletas'),
        ('celulares', 'Celulares'),
        ('televisores', 'Televisores'),
        ('computadoras', 'Computadoras'),
        ('laptops', 'Laptops'),
        ('equipos_de_sonido', 'Equipos de Sonido'),
        ('refrigeradoras', 'Refrigeradoras'),
        ('conservadoras', 'Conservadoras'),
        ('congeladoras', 'Congeladoras'),
        ('automoviles', 'Automóviles'),
    ], string="Tipo de Prenda")

    anio_fabricacion = fields.Integer(string="Año de Fabricación")
    marca = fields.Char(string="Marca")
    modelo = fields.Char(string="Modelo")
    serie = fields.Char(string="Serie")
    placa = fields.Char(string="Placa")
    estado_vehiculo = fields.Char(string="Estado")