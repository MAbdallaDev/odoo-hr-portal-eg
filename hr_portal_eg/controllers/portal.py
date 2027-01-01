import logging
import re
from urllib.parse import quote

import psycopg2

from odoo import models
from odoo.http import request, route

from odoo.addons.portal.controllers.portal import CustomerPortal

from ..tools.validation import HpeUserError

_logger = logging.getLogger(__name__)

HPE_NOTICE_PARAM = "hpe_notice"
HPE_URL_PREFIX = "/my/ess"
HPE_ICON_PATTERN = re.compile(r"^fa-[a-z0-9-]+$")
HPE_DEFAULT_ICON = "fa-circle"
HPE_CARD_TONES = ("neutral", "success", "warning", "danger")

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
            title=title or request.env._("Employee Self-Service"),
            hpe_page_key=page_key,
            hpe_employee=employee._hpe_portal_header_values(),
            hpe_nav_items=self._hpe_sort_items(
                self._hpe_clean_tiles(
                    self._hpe_safe_hook(employee, "_hpe_service_tiles")
                )
            ),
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
        """Return our own fixed text, or the generic one for any native error."""
        if isinstance(exc, HpeUserError):
            return str(exc)
        return self._hpe_generic_error()

    def _hpe_dashboard_items(self, employee):
        """Return (cards, tiles): cleaned, sorted lists of plain dicts."""
        cards = self._hpe_clean_cards(
            self._hpe_safe_hook(employee, "_hpe_dashboard_cards")
        )
        tiles = self._hpe_clean_tiles(
            self._hpe_safe_hook(employee, "_hpe_service_tiles")
        )
        return self._hpe_sort_items(cards), self._hpe_sort_items(tiles)

    def _hpe_safe_hook(self, employee, name):
        """Return the list that the hook `name` of the employee gives, or []."""
        try:
            result = getattr(employee, name)()
        except psycopg2.Error:
            # The transaction is aborted: Odoo has to retry or fail the request.
            raise
        except Exception:
            # deliberate: a contributor must never break the portal
            _logger.exception(
                "Dashboard hook %s failed for employee %s", name, employee.id
            )
            return []
        # Only a list: a generator would run, and could fail, after this method.
        if not isinstance(result, list):
            _logger.error(
                "Dashboard hook %s returned %s, not a list, for employee %s",
                name,
                type(result).__name__,
                employee.id,
            )
            return []
        return result

    def _hpe_is_own_url(self, url):
        """Tell whether the link stays under /my/ess, as a browser reads it."""
        return (
            isinstance(url, str)
            and (url == HPE_URL_PREFIX or url.startswith(HPE_URL_PREFIX + "/"))
            and bool(_LOCAL_PATH_RE.fullmatch(url))
            and url == url.strip()
            and "%2e" not in url.lower()
            and ".." not in re.split(r"[?#]", url, maxsplit=1)[0].split("/")
        )

    def _hpe_clean_cards(self, cards):
        """Drop cards without an own link; make the texts and the tone safe to show."""
        cleaned = []
        for card in cards or []:
            if not isinstance(card, dict) or not self._hpe_is_own_url(card.get("url")):
                continue
            item = dict(card)
            for key in ("title", "value", "subtitle"):
                text = card.get(key)
                item[key] = "" if text is None else str(text)
            if card.get("tone") not in HPE_CARD_TONES:
                item["tone"] = "neutral"
            cleaned.append(item)
        return cleaned

    def _hpe_clean_tiles(self, tiles):
        """Drop unsafe tile links and fill the defaults of the other keys."""
        cleaned = []
        for tile in tiles or []:
            if not isinstance(tile, dict) or not self._hpe_is_own_url(tile.get("url")):
                continue
            item = dict(tile)
            icon = tile.get("icon")
            if not isinstance(icon, str) or not HPE_ICON_PATTERN.fullmatch(icon):
                item["icon"] = HPE_DEFAULT_ICON
            title = tile.get("title")
            item["title"] = "" if title is None else str(title)
            sequence = tile.get("sequence", 100)
            item["sequence"] = (
                sequence
                if isinstance(sequence, (int, float)) and not isinstance(sequence, bool)
                else 100
            )
            cleaned.append(item)
        return cleaned

    def _hpe_sort_items(self, items):
        """Return the items sorted by (sequence, key); equal items keep their order."""

        def sort_key(item):
            sequence = item.get("sequence", 100)
            if not isinstance(sequence, (int, float)) or isinstance(sequence, bool):
                sequence = 100
            return (sequence, str(item.get("key", "")))

        return sorted(items, key=sort_key)

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        path = request.httprequest.path.rstrip("/")
        if not counters and not path.endswith("/my/counters"):
            values["hpe_has_access"] = bool(
                request.env["hr.employee"]._hpe_get_portal_employee()
            )
        return values

    @route()
    def home(self, **kw):
        response = super().home(**kw)
        # The block of the user is drawn before the layout, which sets it again.
        response.qcontext["hpe_header"] = request.env[
            "hr.employee"
        ]._hpe_account_header_values()
        code = kw.get(HPE_NOTICE_PARAM)
        notice = self._hpe_notice_text(code)
        # A stale "no access" link must not contradict the entry card shown below it.
        if code == "no_access" and response.qcontext.get("hpe_has_access"):
            notice = None
        if notice:
            response.qcontext["hpe_notice"] = notice
            response.qcontext["hpe_notice_tone"] = self._hpe_notice_tone(code)
        return response

    @route(
        "/my/ess",
        type="http",
        auth="user",
        website=True,
        readonly=True,
        methods=["GET"],
    )
    def hpe_dashboard(self, **kw):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        cards, tiles = self._hpe_dashboard_items(employee)
        values = {
            "hpe_cards": cards,
            "hpe_tiles": tiles,
            "employee": employee,
            "header": employee._hpe_portal_header_values(),
        }
        return self._hpe_render(
            "hr_portal_eg.portal_hpe_dashboard",
            values,
            page_key="dashboard",
        )
