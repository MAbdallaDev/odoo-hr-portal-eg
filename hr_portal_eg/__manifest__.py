{
    "name": "Employee Self-Service (ESS) HR Portal – Egypt",
    "summary": "Employee self-service portal for Odoo Community",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "license": "LGPL-3",
    "author": "Mostafa Abdallah",
    "website": "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
    "depends": ["hr", "portal"],
    "data": [
        "security/hr_portal_eg_security.xml",
        "views/portal_templates.xml",
    ],
    "demo": [
        "data/hpe_demo_companies.xml",
        "data/hpe_demo_users.xml",
        "data/hpe_demo_employees.xml",
    ],
    "assets": {
        "web.assets_frontend": ["hr_portal_eg/static/src/scss/hpe_portal.scss"],
    },
    "installable": True,
    "auto_install": False,
}
