import logging

import psycopg2

from odoo import models
from odoo.http import request, route

from odoo.addons.hr_portal_eg.controllers.portal import HrPortal

_logger = logging.getLogger(__name__)

HPE_CHECK_PARAMS = ("action", "latitude", "longitude", "accuracy", "position_ts")


class HrPortalAttendance(HrPortal):
    @route(
        "/my/ess/attendance",
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_attendance(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        return self._hpe_render(
            "hr_portal_eg_attendance.portal_hpe_attendance",
            {
                "employee": employee,
                "hpe_att": employee._hpe_attendance_page_values(
                    month=kwargs.get("month")
                ),
                "hpe_title": request.env._("Attendance"),
            },
            "attendance",
        )

    def _hpe_attendance_answer(self, code, message):
        return {
            "ok": False,
            "code": code,
            "message": message,
            "state": False,
            "location_name": False,
            "distance_m": False,
        }

    @route(
        "/my/ess/attendance/check",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_attendance_check(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            # An AJAX caller gets JSON, not the redirect.
            return request.make_json_response(
                self._hpe_attendance_answer(
                    "no_access", self._hpe_notice_text("no_access")
                )
            )
        values = [kwargs.get(name) for name in HPE_CHECK_PARAMS]
        try:
            result = employee._hpe_attendance_check(
                *values,
                ip_address=request.geoip.ip,
                browser=request.httprequest.user_agent.browser,
            )
        except psycopg2.OperationalError:
            # Odoo retries the request after a serialization failure (D16).
            raise
        except Exception:
            _logger.exception("Attendance check failed")
            result = self._hpe_attendance_answer("error", self._hpe_generic_error())
        return request.make_json_response(result)
