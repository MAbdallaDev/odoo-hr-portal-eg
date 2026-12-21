from odoo import models
from odoo.http import request, route

from .portal import HrPortal


class HrPortalProfile(HrPortal):
    @route(
        "/my/ess/profile",
        type="http",
        auth="user",
        website=True,
        readonly=True,
        methods=["GET"],
    )
    def hpe_profile(self, **kw):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = {
            "employee": employee,
            "profile": employee._hpe_profile_values(),
            "hpe_title": request.env._("My Profile"),
        }
        return self._hpe_render("hr_portal_eg.portal_hpe_profile", values, "profile")

    @route(
        "/my/ess/contract",
        type="http",
        auth="user",
        website=True,
        readonly=True,
        methods=["GET"],
    )
    def hpe_contract(self, **kw):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = {
            "employee": employee,
            "contract": employee._hpe_contract_values(),
            "hpe_title": request.env._("My Contract"),
        }
        return self._hpe_render("hr_portal_eg.portal_hpe_contract", values, "contract")

    @route(
        "/my/ess/department",
        type="http",
        auth="user",
        website=True,
        readonly=True,
        methods=["GET"],
    )
    def hpe_department(self, **kw):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = {
            "employee": employee,
            "department": employee._hpe_department_values(),
            "hpe_title": request.env._("My Department"),
        }
        return self._hpe_render(
            "hr_portal_eg.portal_hpe_department", values, "department"
        )
