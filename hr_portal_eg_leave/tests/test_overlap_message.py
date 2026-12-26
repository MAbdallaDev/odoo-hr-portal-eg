"""A refused overlap names the own request that is in the way (FR-029)."""

from unittest.mock import patch

from lxml import html

from odoo.tests import tagged
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg.tests.translation_helpers import (
    HPE_ARABIC_LANG,
    HpeArabicMixin,
)
from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveHttpCommon

ADDON = "hr_portal_eg_leave"
MORE = " There are more requests in this period."


@tagged("post_install", "-at_install", "hpe_security")
class TestOverlapMessage(HpeArabicMixin, HpeLeaveHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", ADDON], cls.user_b)

    def _message(self, start, end=None, lang="en_US", leave_type=None):
        """Ask for these days and return the text of the refusal, or "" without one."""
        employee = self.employee_a.with_user(self.user_a).with_context(lang=lang)
        values = self._hpe_values(
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(start if end is None else end),
        )
        try:
            employee._hpe_leave_check(values)
        except HpeUserError as error:
            return str(error)
        return ""

    def _leave(self, start, end=None, employee=None, leave_type=None, **kw):
        return self._hpe_make_leave(
            employee or self.employee_a,
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(start if end is None else end),
            **kw,
        )

    def _authorization(self, day, start=9.0, end=11.0, **kw):
        return self._leave(
            day,
            leave_type=self.type_hours,
            request_hour_from=start,
            request_hour_to=end,
            **kw,
        )

    def _date(self, offset):
        return format_date(self.env(context={"lang": "en_US"}), self._hpe_day(offset))

    def test_authorization_named(self):
        self._authorization(0, 9.0, 10.5)

        self.assertEqual(
            self._message(0),
            f"You already have an authorization on {self._date(0)} "
            "from 09:00 to 10:30 (Pending).",
        )

    def test_time_off_named(self):
        self._leave(0, 2)
        self._leave(4, leave_type=self.type_half, request_date_from_period="pm")

        self.assertEqual(
            self._message(1),
            f"You already have time off from {self._date(0)} to {self._date(2)}: "
            "HPE Free (Pending).",
        )
        self.assertEqual(
            self._message(4),
            f"You already have time off on {self._date(4)}: HPE Half (Pending).",
        )

    def test_status_named(self):
        two_steps = self._hpe_new_type("HPE Two Steps", leave_validation_type="both")
        self._leave(0, state="validate")
        self._leave(1, leave_type=two_steps, state="validate1")
        self._authorization(2, state="validate")

        for day, status in ((0, "Approved"), (1, "Pending"), (2, "Approved")):
            with self.subTest(day=day):
                self.assertTrue(self._message(day).endswith(f"({status})."))

    def test_first_of_several(self):
        # Created in another order: the first by date counts.
        self._leave(3)
        self._authorization(1)
        self._leave(2)

        message = self._message(0, 4)

        self.assertIn(f"an authorization on {self._date(1)}", message)
        self.assertTrue(message.endswith(MORE))
        self.assertNotIn(self._date(2), message)
        self.assertNotIn(self._date(3), message)

    def test_colleague_never_named(self):
        secret = self._hpe_new_type("HPE Secret")
        self._leave(0, 4, employee=self.employee_b, leave_type=secret)
        self.assertEqual(self._message(0, 4), "")

        # The own request comes later: the one of the colleague would be the first.
        self._leave(3)
        self.assertEqual(
            self._message(0, 4),
            f"You already have time off on {self._date(3)}: HPE Free (Pending).",
        )

    def test_not_counted_by_odoo(self):
        on_top = self._hpe_new_type(
            "HPE On Top", allow_request_on_top=True, time_type="other"
        )
        self._leave(0, state="refuse")
        self._leave(1, state="cancel")
        self._leave(2, leave_type=on_top)
        self.assertEqual(self._message(0, 2), "")

        self._leave(3)
        self.assertEqual(
            self._message(0, 4),
            f"You already have time off on {self._date(3)}: HPE Free (Pending).",
        )
        # Such a type is allowed over every other request.
        self.assertEqual(self._message(3, leave_type=on_top), "")

    def test_unknown_reason_keeps_general_text(self):
        """Another addon may refuse for its own reason: its text is never shown."""

        def refuse(leaves):
            leaves.dashboard_warning_message = "HPE Employee B is away"

        leave_class = type(self.env["hr.leave"])
        with patch.object(leave_class, "_compute_dashboard_warning_message", refuse):
            self.assertEqual(
                self._message(0), "You already have time off on some of these days."
            )

    def test_arabic_message(self):
        self._authorization(0)
        self._leave(1, 2, state="validate")
        self._leave(3)
        arabic = self.env(context={"lang": HPE_ARABIC_LANG})
        first, second, third, last = (
            format_date(arabic, self._hpe_day(day)) for day in range(4)
        )

        self.assertEqual(
            self._message(0, lang=HPE_ARABIC_LANG),
            f"لديك بالفعل إذن يوم {first} من 09:00 إلى 11:00 (قيد الموافقة).",
        )
        self.assertEqual(
            self._message(1, lang=HPE_ARABIC_LANG),
            f"لديك بالفعل إجازة من {second} إلى {third}: HPE Free (تمت الموافقة).",
        )
        self.assertEqual(
            self._message(3, lang=HPE_ARABIC_LANG),
            f"لديك بالفعل إجازة يوم {last}: HPE Free (قيد الموافقة).",
        )
        self.assertTrue(
            self._message(0, 4, lang=HPE_ARABIC_LANG).endswith(
                " توجد طلبات أخرى في هذه الفترة."
            )
        )

    def test_page_and_preview(self):
        self.type_free.name = "<b>HPE Bold</b>"
        self._leave(0, state="validate")
        self._hpe_login("hpe_emp_a")
        expected = (
            f"You already have time off on {self._date(0)}: <b>HPE Bold</b> (Approved)."
        )
        before = self.env["hr.leave"].search_count([])

        values = self._hpe_values(self.type_free, self._hpe_day(0), self._hpe_day(0))
        response = self._hpe_post("/my/ess/time-off/new", values)
        self.assertEqual(response.status_code, 200)
        alerts = html.fromstring(response.text).xpath("//*[@role='alert']")
        self.assertIn(expected, [alert.text_content().strip() for alert in alerts])
        self.assertNotIn("<b>HPE Bold", response.text)

        # Odoo counts approved time as free, so the preview has no duration to show.
        hours = {
            "form": "authorization",
            "request_date_from": self._hpe_day(0).isoformat(),
            "request_hour_from": "9",
            "request_hour_to": "11",
        }
        answer = self._hpe_post("/my/ess/time-off/preview", hours).json()
        self.assertEqual(answer, {"ok": False, "message": expected})
        self.assertEqual(self.env["hr.leave"].search_count([]), before)
