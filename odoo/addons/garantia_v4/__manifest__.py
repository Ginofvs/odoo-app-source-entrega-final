{
    'name': 'Garantía en Contactos',
    'version': '1.0',
    'category': 'Sales',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',  # Archivo de seguridad
        'views/res_partner_views.xml',   # Vista XML
    ],
    'installable': True,
    'application': False,
}
