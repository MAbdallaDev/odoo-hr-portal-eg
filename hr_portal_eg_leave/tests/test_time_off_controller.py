import re

from lxml import html

from odoo.tests import tagged

from .common import HpeLeaveHttpCommon

PAGE = "/my/ess/time-off"


class HpeTimeOffPageMixin:
    def _get(self, url=PAGE, status=200):
        response = self.url_open(url, allow_redirects=False)
        self.assertEqual(response.status_code, status, url)
        return response.text

    def _tree(self, url=PAGE):
        return html.fromstring(self._get(url))

    def _own_leave(self, leave_type=None, start=0, end=None, **kw):
        end = start if end is None else end
        return self._hpe_make_leave(
            self.employee_a,
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **kw,
        )

    def _leaves(self, employee=None):
        employee = employee or self.employee_a
        return self.env["hr.leave"].sudo().search([("employee_id", "=", employee.id)])

    def _notices(self, tree):
        """Return [(tone class, text)] of the notices of a page."""
        return [
            (node.get("class").split()[1], node.text_content().strip())
            for node in tree.xpath("//div[contains(@class, 'o_hpe_notice')]")
        ]


@tagged("post_install", "-at_install")
class TestTimeOffPages(HpeTimeOffPageMixin, HpeLeaveHttpCommon):
    def test_list_renders_for_employee(self):
        self._own_leave()
        self._hpe_login("hpe_emp_a")
        tree = self._tree()
        text = tree.text_content()
        self.assertIn("Time Off", text)
        for label, url in (
            ("Request time off", f"{PAGE}/new"),
            ("Request authorization", f"{PAGE}/authorization"),
        ):
            links = tree.xpath(f"//a[@href='{url}']")
            self.assertEqual([a.text_content().strip() for a in links], [label])
        # The same rows twice: a table on a wide screen, cards on a phone.
        self.assertEqual(
            len(tree.xpath("//table[@id='hpe_time_off_table']/tbody/tr")), 1
        )
        self.assertEqual(
            len(tree.xpath("//a[contains(@class, 'o_hpe_leave_card')]")), 1
        )

    def test_authorization_button_needs_the_setting(self):
        self.company_a.hpe_authorization_type_id = False
        self._hpe_login("hpe_emp_a")
        self.assertNotIn("Request authorization", self._get())

    def test_list_shows_balance_and_status(self):
        self._own_leave()
        self._hpe_login("hpe_emp_a")
        text = self._tree().text_content()
        for expected in ("HPE Paid", "10 days", "HPE Free", "Pending"):
            self.assertIn(expected, text)

    def test_list_empty_state(self):
        self._hpe_login("hpe_emp_a")
        tree = self._tree()
        self.assertIn("You have no time off requests yet.", tree.text_content())
        self.assertEqual(len(tree.xpath(f"//a[@href='{PAGE}/new']")), 1)

    def test_list_shows_only_own_requests(self):
        unique = self._hpe_new_type("HPE Only For B")
        self._hpe_make_leave(
            self.employee_b, unique, self._hpe_day(0), self._hpe_day(0)
        )
        self._hpe_login("hpe_emp_a")
        self.assertNotIn("HPE Only For B", self._get())
        self._hpe_login("hpe_emp_b")
        self.assertIn("HPE Only For B", self._get())

    def test_pager_second_page(self):
        for week in range(1, 6):
            for offset in range(5):
                day = self._hpe_day(offset, weeks=week)
                self._hpe_make_leave(self.employee_a, self.type_free, day, day)
        self._hpe_login("hpe_emp_a")
        for query, rows in (
            ("", 20),
            ("?page=2", 5),
            ("?page=abc", 20),
            ("?page=0", 20),
            ("?page=-3", 20),
            ("?page=99999999999", 20),
        ):
            with self.subTest(query=query):
                tree = self._tree(PAGE + query)
                self.assertEqual(
                    len(tree.xpath("//table[@id='hpe_time_off_table']/tbody/tr")), rows
                )
                self.assertTrue(tree.xpath("//ul[contains(@class, 'pagination')]"))

    def test_notice_code_rendered(self):
        self._hpe_login("hpe_emp_a")
        cases = {
            "time_off_submitted": ("success", "Your time off request was submitted."),
            "time_off_withdrawn": ("success", "Your time off request was withdrawn."),
            "time_off_cancelled": ("success", "Your time off request was cancelled."),
            "time_off_locked": (
                "warning",
                "This request can no longer be changed from the portal. "
                "Please contact HR.",
            ),
            "time_off_reason_too_long": (
                "warning",
                "The reason is too long. The maximum is 500 characters.",
            ),
        }
        for code, (tone, text) in cases.items():
            with self.subTest(code=code):
                tree = self._tree(f"{PAGE}?hpe_notice={code}")
                self.assertEqual(self._notices(tree), [(f"alert-{tone}", text)])
        self.assertEqual(self._notices(self._tree(f"{PAGE}?hpe_notice=<script>")), [])

    def test_list_get_creates_no_records(self):
        self._own_leave()
        counts = [
            self.env[model].sudo().search_count([])
            for model in ("hr.leave", "mail.message", "mail.activity")
        ]
        self._hpe_login("hpe_emp_a")
        self._get()
        self.assertEqual(
            counts,
            [
                self.env[model].sudo().search_count([])
                for model in ("hr.leave", "mail.message", "mail.activity")
            ],
        )

    def test_status_badge_classes(self):
        expected = {
            "confirm": ("Pending", "warning"),
            "validate": ("Approved", "success"),
            "refuse": ("Refused", "danger"),
            "cancel": ("Cancelled", "secondary"),
        }
        for week, state in enumerate(expected, 1):
            day = self._hpe_day(0, weeks=week)
            self._hpe_make_leave(self.employee_a, self.type_free, day, day, state=state)
        self._hpe_login("hpe_emp_a")
        tree = self._tree()
        found = {
            (
                badge.text_content().strip(),
                re.search(r"text-bg-(\w+)", badge.get("class"))[1],
            )
            for badge in tree.xpath("//section//*[contains(@class, 'text-bg-')]")
        }
        self.assertEqual(found, set(expected.values()))
