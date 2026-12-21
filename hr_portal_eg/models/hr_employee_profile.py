# pylint: disable=consider-merging-classes-inherited
from odoo import models
from odoo.tools.image import image_data_uri


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_profile_values(self):
        """Return the plain strings of the My Profile page."""
        self.ensure_one()
        # sudo: portal users cannot read hr.employee; self is the session employee.
        employee = self.sudo()
        version = employee.current_version_id
        raw = employee.avatar_128
        avatar = ""
        if raw:
            avatar = image_data_uri(raw if isinstance(raw, bytes) else raw.encode())
        return {
            "name": employee.name or "",
            "avatar": avatar,
            "job_title": (
                version.job_title or version.job_id.name or "" if version else ""
            ),
            "company": employee.company_id.name or "",
            "department": (version.department_id.name or "" if version else ""),
            "work_email": employee.work_email or "",
            "work_phone": employee.work_phone or "",
            "mobile_phone": employee.mobile_phone or "",
        }
