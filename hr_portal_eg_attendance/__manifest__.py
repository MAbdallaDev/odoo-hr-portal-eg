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
        "views/hr_work_location_views.xml",
        "views/menus.xml",
    ],
    "installable": True,
    "auto_install": False,
}
