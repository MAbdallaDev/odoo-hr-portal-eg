import logging

import psycopg2

from odoo import models
from odoo.http import content_disposition, request, route

from odoo.addons.hr_portal_eg.controllers.portal import HPE_NOTICE_PARAM, HrPortal
from odoo.addons.hr_portal_eg.tools.validation import (
    HPE_ALLOWED_MIMES,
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
HPE_AUTHORIZATION_PREVIEW_KEYS = (
    "request_date_from",
    "request_hour_from",
    "request_hour_to",
)
HPE_AUTHORIZATION_KEYS = (*HPE_AUTHORIZATION_PREVIEW_KEYS, "name")
# The page of the request adds to these what is left in the month.
HPE_AUTHORIZATION_NOTICES = (
    "authorization_submitted",
    "authorization_withdrawn",
    "authorization_cancelled",
)


class HrPortalLeave(HrPortal):
    def _hpe_notice_messages(self):
        return {
            **super()._hpe_notice_messages(),
            "time_off_submitted": request.env._("Your time off request was submitted."),
            "time_off_withdrawn": request.env._("Your time off request was withdrawn."),
            "time_off_cancelled": request.env._("Your time off request was cancelled."),
            "authorization_submitted": request.env._(
                "Your authorization request was submitted."
            ),
            "authorization_withdrawn": request.env._(
                "Your authorization request was withdrawn."
            ),
            "authorization_cancelled": request.env._(
                "Your authorization request was cancelled."
            ),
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
            "authorization_submitted": "success",
            "authorization_withdrawn": "success",
            "authorization_cancelled": "success",
        }

    # The pager of Odoo links to /page/2
    @route(
        [HPE_TIME_OFF_URL, f"{HPE_TIME_OFF_URL}/page/<int:page>"],
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off(self, page=1, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        try:
            page = parse_int(str(page), 1, 100000)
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
        response, message = self._hpe_create_request(employee, values, upload=upload)
        return response or self._hpe_render_time_off_form(
            employee, form=values, error=message
        )

    def _hpe_notice_code(self, done, authorization):
        """Return the notice code of a change: an authorization has its own words."""
        return f"{'authorization' if authorization else 'time_off'}_{done}"

    def _hpe_create_request(self, employee, values, **options):
        """Create the request. Return (redirect to it, None) or (None, fixed text)."""
        try:
            leave_id = employee._hpe_leave_create(values, **options)
        except HpeUserError as error:
            return None, self._hpe_error_message(error)
        except psycopg2.OperationalError:
            # Odoo runs the request again after a serialization failure.
            raise
        except Exception:
            _logger.exception("time off submit failed")
            return None, self._hpe_generic_error()
        url = f"{HPE_TIME_OFF_URL}/{leave_id}"
        notice = self._hpe_notice_code("submitted", options.get("authorization"))
        return self._hpe_redirect(url, notice=notice), None

    def _hpe_render_authorization_form(self, employee, form=None, error=False):
        values = employee._hpe_authorization_form_values()
        if values is None:
            return self._hpe_redirect(HPE_TIME_OFF_URL)
        return self._hpe_render(
            "hr_portal_eg_leave.portal_hpe_time_off_authorization",
            {
                **values,
                "employee": employee,
                "hpe_title": request.env._("Request authorization"),
                "hpe_error": error,
                "form": form or {},
            },
            "time_off",
        )

    @route(
        f"{HPE_TIME_OFF_URL}/authorization",
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off_authorization(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        return self._hpe_render_authorization_form(employee)

    @route(
        f"{HPE_TIME_OFF_URL}/authorization",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
    )
    def hpe_time_off_authorization_submit(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = self._hpe_posted_values(HPE_AUTHORIZATION_KEYS)
        response, message = self._hpe_create_request(
            employee, values, authorization=True
        )
        # Without an authorization type nothing was created and the form redirects.
        return response or self._hpe_render_authorization_form(
            employee, form=values, error=message
        )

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
        authorization = request.params.get("form") == "authorization"
        values = self._hpe_posted_values(
            HPE_AUTHORIZATION_PREVIEW_KEYS if authorization else HPE_LEAVE_PREVIEW_KEYS
        )
        return request.make_json_response(
            employee._hpe_leave_preview(values, authorization=authorization)
        )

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
        response = self._hpe_render(
            "hr_portal_eg_leave.portal_hpe_time_off_detail",
            {
                "employee": employee,
                "hpe_title": title,
                "leave": leave,
                "reason_max": HPE_LEAVE_REASON_MAX,
            },
            "time_off",
        )
        # The code in the address only chooses the sentence; the number is counted now.
        code = request.httprequest.args.get(HPE_NOTICE_PARAM)
        if leave["left_text"] and code in HPE_AUTHORIZATION_NOTICES:
            notice = response.qcontext["hpe_notice"]
            response.qcontext["hpe_notice"] = f"{notice} {leave['left_text']}"
        return response

    @route(
        f"{HPE_TIME_OFF_URL}/<int:leave_id>/document/<int:attachment_id>",
        type="http",
        auth="user",
        methods=["GET"],
        website=True,
        readonly=True,
    )
    def hpe_time_off_document(self, leave_id, attachment_id, **kwargs):
        """Open a file that the employee attached to an own request."""
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        document = employee._hpe_leave_document(leave_id, attachment_id)
        if document is None:
            raise request.not_found()
        name, mimetype, content = document
        # Only the types of the upload are shown in the browser, all others are saved
        is_known = mimetype in HPE_ALLOWED_MIMES
        return request.make_response(
            content,
            headers=[
                ("Content-Type", mimetype if is_known else "application/octet-stream"),
                ("Content-Length", len(content)),
                (
                    "Content-Disposition",
                    content_disposition(name, "inline" if is_known else "attachment"),
                ),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
            ],
        )

    def _hpe_change_request(self, leave_id, method, *args, done, back):
        """Run a change of an own request and return the redirect that follows it."""
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        # Asked first: a withdrawn request is gone.
        authorization = employee._hpe_leave_is_authorization(leave_id)
        notice = self._hpe_notice_code(done, authorization)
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
            leave_id, "_hpe_leave_withdraw", done="withdrawn", back=""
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
            done="cancelled",
            back=detail,
        )
