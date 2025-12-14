{
    'name': 'Contacto Aval',
    'version': '1.0',
    'summary': 'Agrega una pestaña para registrar avales en contactos',
    'category': 'Contacts',
    'author': 'SSE',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',  # Agrega esta línea
        'views/res_partner_views.xml',
    ],
    'installable': True,
    'application': False,
}
