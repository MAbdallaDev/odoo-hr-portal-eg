from odoo import models
from odoo.http import request, route

from odoo.addons.hr_portal_eg.controllers.portal import HrPortal
from odoo.addons.hr_portal_eg.tools.validation import HpeUserError, parse_int
from odoo.addons.portal.controllers.portal import pager as portal_pager

HPE_TIME_OFF_URL = "/my/ess/time-off"


class HrPortalLeave(HrPortal):
    def _hpe_notice_messages(self):
        return {
            **super()._hpe_notice_messages(),
            "time_off_submitted": request.env._("Your time off request was submitted."),
            "time_off_withdrawn": request.env._("Your time off request was withdrawn."),
            "time_off_cancelled": request.env._("Your time off request was cancelled."),
            "time_off_locked": request.env._(
                "This request can no longer be changed from the portal. "
                "Please contact HR."
            ),
            "time_off_reason_too_long": request.env._(
                "The reason is too long. The maximum is 500 characters."
            ),
        }

    def _hpe_notice_tones(self):
        return {
            **super()._hpe_notice_tones(),
            "time_off_submitted": "success",
            "time_off_withdrawn": "success",
            "time_off_cancelled": "success",
        }

    @route(
        HPE_TIME_OFF_URL,
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        try:
            page = parse_int(kwargs.get("page"), 1, 100000)
        except HpeUserError:
            page = 1
        values = employee._hpe_time_off_page_values(page=page)
        return self._hpe_render(
            "hr_portal_eg_leave.portal_hpe_time_off",
            {
                **values,
                "employee": employee,
                "hpe_title": request.env._("Time Off"),
                "pager": portal_pager(
                    url=HPE_TIME_OFF_URL,
                    total=values["total"],
                    page=page,
                    step=values["step"],
                ),
            },
            "time_off",
        )
