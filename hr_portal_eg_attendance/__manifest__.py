{
    "name": "ESS HR Portal – Egypt: Attendance",
    "summary": "Geofenced check-in and check-out from the employee portal",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "license": "LGPL-3",
    "author": "Mostafa Abdallah",
    "website": "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
    "depends": ["hr_portal_eg", "hr_attendance"],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "views/hr_work_location_views.xml",
        "views/hr_employee_views.xml",
        "views/hr_attendance_views.xml",
        "views/res_config_settings_views.xml",
        "views/menus.xml",
        "views/portal_templates.xml",
    ],
    "demo": ["demo/hr_portal_eg_attendance_demo.xml"],
    "assets": {
        "web.assets_frontend": [
            "hr_portal_eg_attendance/static/src/interactions/**/*",
            "hr_portal_eg_attendance/static/src/scss/**/*",
        ],
    },
    "installable": True,
    "auto_install": False,
}
