import logging

import psycopg2

from odoo import models
from odoo.http import request, route

from odoo.addons.hr_portal_eg.controllers.portal import HrPortal
from odoo.addons.hr_portal_eg.tools.validation import (
    HpeUserError,
    clean_text,
    parse_int,
)
from odoo.addons.portal.controllers.portal import pager as portal_pager

from ..models.hr_leave import HPE_LEAVE_REASON_MAX

_logger = logging.getLogger(__name__)

HPE_TIME_OFF_URL = "/my/ess/time-off"
HPE_LEAVE_PREVIEW_KEYS = (
    "holiday_status_id",
    "leave_length",
    "request_date_from",
    "request_date_to",
    "half_day_date",
    "half_day_period",
)
ALLOWED_KEYS = (*HPE_LEAVE_PREVIEW_KEYS, "name")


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

    def _hpe_posted_values(self, keys):
        """Return the posted text of the allowed keys; a file is not text."""
        posted = {key: request.params.get(key) for key in keys}
        return {
            key: value if isinstance(value, str) else None
            for key, value in posted.items()
        }

    def _hpe_render_time_off_form(self, employee, form=None, error=False):
        return self._hpe_render(
            "hr_portal_eg_leave.portal_hpe_time_off_new",
            {
                **employee._hpe_leave_form_values(),
                "employee": employee,
                "hpe_title": request.env._("Request time off"),
                "hpe_error": error,
                "form": form or {},
            },
            "time_off",
        )

    @route(
        f"{HPE_TIME_OFF_URL}/new",
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off_new(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        return self._hpe_render_time_off_form(employee)

    @route(
        f"{HPE_TIME_OFF_URL}/new",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_time_off_submit(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = self._hpe_posted_values(ALLOWED_KEYS)
        upload = request.httprequest.files.get("attachment")
        if not upload or not upload.filename:
            upload = None
        try:
            leave_id = employee._hpe_leave_create(values, upload)
        except HpeUserError as error:
            message = self._hpe_error_message(error)
        except psycopg2.OperationalError:
            # Odoo runs the request again after a serialization failure.
            raise
        except Exception:
            _logger.exception("time off submit failed")
            message = self._hpe_generic_error()
        else:
            return self._hpe_redirect(
                f"{HPE_TIME_OFF_URL}/{leave_id}", notice="time_off_submitted"
            )
        return self._hpe_render_time_off_form(employee, form=values, error=message)

    @route(
        f"{HPE_TIME_OFF_URL}/preview",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_time_off_preview(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            message = self._hpe_notice_text("no_access")
            return request.make_json_response(
                {"ok": False, "message": message}, status=403
            )
        values = self._hpe_posted_values(HPE_LEAVE_PREVIEW_KEYS)
        return request.make_json_response(employee._hpe_leave_preview(values))

    @route(
        f"{HPE_TIME_OFF_URL}/<int:leave_id>",
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off_detail(self, leave_id, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        leave = employee._hpe_leave_detail_values(leave_id)
        if leave is None:
            raise request.not_found()
        title = (
            request.env._("Authorization")
            if leave["is_authorization"]
            else request.env._("Time off request")
        )
        return self._hpe_render(
            "hr_portal_eg_leave.portal_hpe_time_off_detail",
            {
                "employee": employee,
                "hpe_title": title,
                "leave": leave,
                "reason_max": HPE_LEAVE_REASON_MAX,
            },
            "time_off",
        )

    def _hpe_change_request(self, leave_id, method, *args, notice, back):
        """Run a change of an own request and return the redirect that follows it."""
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        try:
            found = getattr(employee, method)(leave_id, *args)
        except HpeUserError:
            found, notice, back = True, "time_off_locked", f"/{leave_id}"
        except psycopg2.OperationalError:
            # Odoo runs the request again after a serialization failure.
            raise
        except Exception:
            _logger.exception("time off change failed")
            found, notice, back = True, "time_off_locked", f"/{leave_id}"
        if not found:
            raise request.not_found()
        return self._hpe_redirect(f"{HPE_TIME_OFF_URL}{back}", notice=notice)

    @route(
        f"{HPE_TIME_OFF_URL}/<int:leave_id>/withdraw",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_time_off_withdraw(self, leave_id, **kwargs):
        return self._hpe_change_request(
            leave_id, "_hpe_leave_withdraw", notice="time_off_withdrawn", back=""
        )

    @route(
        f"{HPE_TIME_OFF_URL}/<int:leave_id>/cancel",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_time_off_cancel(self, leave_id, **kwargs):
        detail = f"/{leave_id}"
        reason = self._hpe_posted_values(("reason",))["reason"]
        try:
            reason = clean_text(reason, HPE_LEAVE_REASON_MAX)
        except HpeUserError:
            return self._hpe_redirect(
                f"{HPE_TIME_OFF_URL}{detail}", notice="time_off_reason_too_long"
            )
        return self._hpe_change_request(
            leave_id,
            "_hpe_leave_cancel",
            reason,
            notice="time_off_cancelled",
            back=detail,
        )
