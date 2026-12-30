{
    "name": "ESS HR Portal – Egypt: Time Off",
    "summary": "Time off requests from the employee portal",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "license": "LGPL-3",
    "author": "Mostafa Abdallah",
    "website": "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
    "depends": ["hr_portal_eg", "hr_holidays"],
    "data": [
        "data/ir_cron_data.xml",
        "views/hr_leave_type_views.xml",
        "views/hr_leave_views.xml",
        "views/res_config_settings_views.xml",
        "views/portal_templates.xml",
    ],
    "demo": ["demo/hr_portal_eg_leave_demo.xml"],
    "assets": {
        "web.assets_frontend": [
            "hr_portal_eg_leave/static/src/scss/**/*",
            "hr_portal_eg_leave/static/src/interactions/**/*",
        ],
    },
    "images": ["static/description/cover.png"],
    "installable": True,
    "auto_install": False,
}
