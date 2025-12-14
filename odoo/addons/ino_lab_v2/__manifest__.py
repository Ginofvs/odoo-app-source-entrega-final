{
    'name': 'Contact Labor Data v2',
    'version': '1.0',
    'category': 'Contacts',
    'summary': 'Adds labor data fields to contacts',
    'description': 'Adds a tab in the contact form for labor-related information.',
    'author': 'SSE',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_partner_views.xml',
    ],
    'installable': True,
    'application': False,
}
