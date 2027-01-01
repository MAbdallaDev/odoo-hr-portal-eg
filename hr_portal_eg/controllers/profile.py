from odoo import models
from odoo.http import content_disposition, request, route

from ..tools.validation import HpeUserError
from .portal import HrPortal


class HrPortalProfile(HrPortal):
    def _hpe_notice_messages(self):
        return {
            **super()._hpe_notice_messages(),
            "contract_pdf_failed": request.env._(
                "The PDF could not be created. Please try again later or contact HR."
            ),
        }

    def _hpe_notice_tones(self):
        return {**super()._hpe_notice_tones(), "contract_pdf_failed": "danger"}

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
            "sheet": employee._hpe_contract_sheet_values(),
            "hpe_title": request.env._("My Contract"),
        }
        return self._hpe_render("hr_portal_eg.portal_hpe_contract", values, "contract")

    @route(
        "/my/ess/contract/pdf",
        type="http",
        auth="user",
        website=True,
        readonly=True,
        methods=["GET"],
    )
    def hpe_contract_pdf(self, **kw):
        """Download the own contract. No id: the employee comes from the session."""
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        try:
            content = employee._hpe_contract_pdf()
        except HpeUserError:
            return self._hpe_redirect("/my/ess/contract", notice="contract_pdf_failed")
        if not content:
            return self._hpe_redirect("/my/ess/contract")
        filename = f"contract-details-{employee._hpe_today().isoformat()}.pdf"
        return request.make_response(
            content,
            headers=[
                ("Content-Type", "application/pdf"),
                ("Content-Length", len(content)),
                ("Content-Disposition", content_disposition(filename)),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
            ],
        )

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
