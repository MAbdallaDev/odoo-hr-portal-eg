"""The messages of an authorization say "authorization", not "time off" (FR-052)."""

from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tests.translation_helpers import HpeArabicMixin

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import PAGE, HpeTimeOffFormMixin


@tagged("post_install", "-at_install")
class TestAuthorizationMessages(
    HpeArabicMixin, HpeTimeOffFormMixin, HpeLeaveHttpCommon
):
    URL = f"{PAGE}/authorization"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg", "hr_portal_eg_leave"], cls.user_b)
        cls.user_a.lang = "en_US"

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _authorization(self, state="confirm", start=9, end=11):
        return self._own_leave(
            self.type_hours,
            state=state,
            request_hour_from=start,
            request_hour_to=end,
        )

    def _hours(self):
        return {
            "request_date_from": self._hpe_day(0).isoformat(),
            "request_hour_from": "9.0",
            "request_hour_to": "11.0",
        }

    def _assert_done(self, response, back, code, english, arabic):
        """The redirect holds the code; the page shows its text in both languages."""
        self.assertEqual(response.status_code, 303)
        path = f"{PAGE}{back}?hpe_notice={code}"
        self.assertTrue(response.headers["Location"].endswith(path), path)
        for url, text in ((path, english), (f"/ar{path}", arabic)):
            with self.subTest(url=url):
                self.assertEqual(
                    self._notices(self._tree(url)), [("alert-success", text)]
                )
        # The browser remembers the language of the last page.
        self.opener.cookies.set("frontend_lang", None)

    def test_submitted(self):
        response = self._submit(self._hours())

        [leave] = self._leaves()
        self._assert_done(
            response,
            f"/{leave.id}",
            "authorization_submitted",
            "Your authorization request was submitted.",
            "تم إرسال طلب الإذن.",
        )

    def test_withdrawn(self):
        leave = self._authorization()

        response = self._hpe_post(f"{PAGE}/{leave.id}/withdraw")

        self.assertEqual(leave.state, "cancel")
        self._assert_done(
            response,
            "",
            "authorization_withdrawn",
            "Your authorization request was withdrawn.",
            "تم سحب طلب الإذن.",
        )

    def test_cancelled(self):
        leave = self._authorization(state="validate")

        response = self._hpe_post(f"{PAGE}/{leave.id}/cancel")

        self.assertEqual(leave.state, "cancel")
        self._assert_done(
            response,
            f"/{leave.id}",
            "authorization_cancelled",
            "Your authorization request was cancelled.",
            "تم إلغاء طلب الإذن.",
        )

    def test_refused_create(self):
        texts = {
            "": "Your authorization request could not be submitted. "
            "Please check the date and the times and try again.",
            "/ar": "تعذر إرسال طلب الإذن. راجع التاريخ والوقت وحاول مرة أخرى.",
        }
        for prefix, text in texts.items():
            self.URL = f"{prefix}{PAGE}/authorization"
            with (
                self.subTest(url=self.URL),
                patch.object(
                    self.registry["hr.leave"],
                    "create",
                    side_effect=ValidationError("HPE Employee B is away"),
                ),
            ):
                tree = self._assert_refused(text, self._hours())
                self.assertNotIn("HPE Employee B", tree.text_content())

    def test_time_off_texts_unchanged(self):
        self.URL = self.NEW
        response = self._submit(self._days())
        [leave] = self._leaves()
        self._assert_done(
            response,
            f"/{leave.id}",
            "time_off_submitted",
            "Your time off request was submitted.",
            "تم إرسال طلب الإجازة.",
        )

        response = self._hpe_post(f"{PAGE}/{leave.id}/withdraw")
        self._assert_done(
            response,
            "",
            "time_off_withdrawn",
            "Your time off request was withdrawn.",
            "تم سحب طلب الإجازة.",
        )

        leave = self._own_leave(state="validate")
        response = self._hpe_post(f"{PAGE}/{leave.id}/cancel")
        self._assert_done(
            response,
            f"/{leave.id}",
            "time_off_cancelled",
            "Your time off request was cancelled.",
            "تم إلغاء طلب الإجازة.",
        )
