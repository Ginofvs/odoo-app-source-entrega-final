{
    'name': 'Loan Dashboard',
    'version': '1.0',
    'summary': 'Custom Dashboard for Loan Management',
    'sequence': -1,
    'description': """Dashboard showing key loan statistics using OWL.""",
    'category': 'Finance',
    'depends': ['base', 'web'],
    'data': [
        'views/loan_dashboard.xml',
    ],
    'images': ['static/description/icon.png'],
    'assets': {
        'web.assets_backend': [
            'loan_dashboard/static/src/components/**/*.js',
            'loan_dashboard/static/src/components/**/*.xml',
            'loan_dashboard/static/src/components/**/*.scss',
        ],
    },
    'installable': True,
    'application': True,
}
