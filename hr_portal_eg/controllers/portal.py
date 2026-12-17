import re
from urllib.parse import quote

from odoo import models
from odoo.exceptions import AccessError, MissingError, UserError, ValidationError
from odoo.http import request, route

from odoo.addons.portal.controllers.portal import CustomerPortal

HPE_NOTICE_PARAM = "hpe_notice"

# A path that stays on this site: one leading "/", no backslash, no control character.
_LOCAL_PATH_RE = re.compile(r"/(?![/\\])[^\\\x00-\x1f\x7f]*")


class HrPortal(CustomerPortal):
    """Base of every Employee Self-Service page: later addons subclass it."""

    def _hpe_employee_or_redirect(self):
        """Return the employee of the session, or a redirect to /my with a notice."""
        employee = request.env["hr.employee"]._hpe_get_portal_employee()
        if not employee:
            return self._hpe_redirect("/my", notice="no_access")
        return employee

    def _hpe_redirect(self, path, notice=None):
        """Redirect (303) to a path of this site, with an optional notice code."""
        if not isinstance(path, str) or not _LOCAL_PATH_RE.fullmatch(path):
            raise ValueError("The redirect path must be a path of this site.")
        if notice:
            separator = "&" if "?" in path else "?"
            path = f"{path}{separator}{HPE_NOTICE_PARAM}={quote(notice, safe='')}"
        return request.redirect(path, code=303)

    def _hpe_render(self, template, values, page_key):
        """Render a page of the portal with the layout values of the suite."""
        values = dict(values)
        employee = values.pop("employee")
        title = values.pop("hpe_title", None)
        qcontext = self._prepare_portal_layout_values()
        qcontext.update(values)
        notice = request.httprequest.args.get(HPE_NOTICE_PARAM)
        qcontext.update(
            page_name="hpe_" + page_key,
            hpe_page_key=page_key,
            hpe_employee=employee._hpe_portal_header_values(),
            hpe_nav_items=self._hpe_sort_items(employee._hpe_service_tiles()),
            hpe_breadcrumbs=self._hpe_breadcrumbs(title),
            hpe_notice=self._hpe_notice_text(notice),
            hpe_notice_tone=self._hpe_notice_tone(notice),
        )
        response = request.render(template, qcontext)
        response.headers["Cache-Control"] = "no-store"
        return response

    def _hpe_breadcrumbs(self, title):
        """Return Home > Employee Self-Service > title (the last item only if given)."""
        items = [
            {"name": request.env._("Home"), "url": "/my"},
            {"name": request.env._("Employee Self-Service"), "url": "/my/ess"},
        ]
        if title:
            items.append({"name": title, "url": None})
        return items

    def _hpe_notice_messages(self):
        """Return {notice code: fixed text}; later addons add codes with super()."""
        return {
            "no_access": request.env._(
                "Your account does not have access to Employee Self-Service. "
                "Please contact HR."
            ),
        }

    def _hpe_notice_tones(self):
        """Return {notice code: alert tone}; a code that is not here is a warning."""
        return {}

    def _hpe_notice_tone(self, code):
        return self._hpe_notice_tones().get(code, "warning")

    def _hpe_notice_text(self, code):
        """Return the text of a known notice code, nothing for any other value."""
        if not isinstance(code, str):
            return None
        return self._hpe_notice_messages().get(code)

    def _hpe_generic_error(self):
        return request.env._("Something went wrong. Please try again or contact HR.")

    def _hpe_error_message(self, exc):
        """Return a message that is safe to show: ours, or the generic one."""
        if isinstance(exc, (AccessError, MissingError)):
            return self._hpe_generic_error()
        if isinstance(exc, (UserError, ValidationError)):
            return str(exc)
        return self._hpe_generic_error()

    def _hpe_sort_items(self, items):
        """Return the items sorted by (sequence, key); equal items keep their order."""
        return sorted(
            items, key=lambda item: (item.get("sequence", 100), item.get("key", ""))
        )

    @route()
    def home(self, **kw):
        response = super().home(**kw)
        code = kw.get(HPE_NOTICE_PARAM)
        notice = self._hpe_notice_text(code)
        if notice:
            response.qcontext["hpe_notice"] = notice
            response.qcontext["hpe_notice_tone"] = self._hpe_notice_tone(code)
        return response

    @route("/my/ess", type="http", auth="user", website=True, methods=["GET"])
    def hpe_dashboard(self, **kw):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        return self._hpe_render(
            "hr_portal_eg.portal_hpe_dashboard",
            {"employee": employee},
            page_key="dashboard",
        )
