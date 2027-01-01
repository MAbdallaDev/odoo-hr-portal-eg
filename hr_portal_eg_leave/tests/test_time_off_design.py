"""Design rules of the time off pages that no other test checks (design-guide.md)."""

import re

from lxml import html

from odoo.tests import tagged
from odoo.tools import file_open

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import PAGE, HpeTimeOffPageMixin

SECTION = "//section[contains(@class, 'o_hpe_time_off')]"
HOSTILE = '<img src="x" class="hostile" onerror="alert(1)"/>\' "'


@tagged("post_install", "-at_install")
class TestTimeOffDesign(HpeTimeOffPageMixin, HpeLeaveHttpCommon):
    def setUp(self):
        super().setUp()
        self.leave = self._own_leave(self.type_paid, end=1, name="Family (A)")
        self.authorization = self._own_leave(
            self.type_hours,
            start=3,
            request_hour_from=9.0,
            request_hour_to=11.0,
        )
        self.urls = (
            PAGE,
            f"{PAGE}/new",
            f"{PAGE}/authorization",
            f"{PAGE}/{self.leave.id}",
            f"{PAGE}/{self.authorization.id}",
        )
        self._hpe_login("hpe_emp_a")

    def _attach(self, leave, name):
        """A document of the employee: the page names no file of somebody else."""
        self.env["ir.attachment"].with_user(self.user_a).sudo().create(
            {
                "name": name,
                "raw": b"%PDF-1.4\n",
                "res_model": "hr.leave",
                "res_id": leave.id,
            }
        )

    def _bdi(self, url, ltr=False):
        path = f"{SECTION}//bdi[@dir='ltr']" if ltr else f"{SECTION}//bdi"
        return [node.text_content().strip() for node in self._tree(url).xpath(path)]

    def test_hostile_values_are_escaped(self):
        """HTML in a name, a description or a file name is shown as text."""
        self.type_paid.name = f"{HOSTILE} type"
        self.leave.sudo().name = f"{HOSTILE} description"
        self._attach(self.leave, f"{HOSTILE} file.pdf")
        shown = {
            PAGE: ["type"],
            f"{PAGE}/new": ["type"],
            f"{PAGE}/{self.leave.id}": ["type", "description", "file.pdf"],
        }
        for url, endings in shown.items():
            tree = self._tree(url)
            with self.subTest(url=url):
                self.assertFalse(tree.xpath("//img[@class='hostile']"))
                for ending in endings:
                    self.assertIn(f"{HOSTILE} {ending}", tree.text_content())
        # A refused form comes back with what was typed.
        for url in (f"{PAGE}/new", f"{PAGE}/authorization"):
            response = self._hpe_post(
                url, {"name": f"{HOSTILE} typed", "request_date_from": HOSTILE}
            )
            tree = html.fromstring(response.text)
            with self.subTest(refused=url):
                self.assertEqual(response.status_code, 200)
                self.assertFalse(tree.xpath("//img[@class='hostile']"))
                self.assertIn(f"{HOSTILE} typed", tree.text_content())

    def test_dates_and_durations_in_ltr_bdi(self):
        """Dates and times read left to right; a duration is text ("2 days")."""
        values = self.employee_a._hpe_leave_detail_values(self.leave.id)
        for url in (PAGE, f"{PAGE}/{self.leave.id}"):
            with self.subTest(url=url):
                ltr = self._bdi(url, ltr=True)
                self.assertIn(values["date_from"], ltr)
                self.assertIn(values["date_to"], ltr)
                self.assertIn(values["duration"], self._bdi(url))
        self.assertIn(
            self.employee_a._hpe_leave_detail_values(self.authorization.id)[
                "date_from"
            ],
            self._bdi(f"{PAGE}/{self.authorization.id}", ltr=True),
        )
        form = self.employee_a._hpe_authorization_form_values()
        ltr = self._bdi(f"{PAGE}/authorization", ltr=True)
        self.assertIn(form["work_start"], ltr)
        self.assertIn(form["work_end"], ltr)

    def test_names_in_bdi(self):
        self.type_paid.name = "HPE Paid (Main)"
        self._attach(self.leave, "note (1).pdf")
        self.assertIn("HPE Paid (Main)", self._bdi(PAGE))
        detail = self._bdi(f"{PAGE}/{self.leave.id}")
        for text in ("HPE Paid (Main)", "Family (A)", "note (1).pdf"):
            with self.subTest(text=text):
                self.assertIn(text, detail)

    def test_decorative_icons_aria_hidden(self):
        for url in self.urls:
            icons = self._tree(url).xpath(
                "//*[contains(concat(' ', normalize-space(@class), ' '), "
                "' o_hpe_page ')]//*[contains(concat(' ', "
                "normalize-space(@class), ' '), ' fa ')]"
            )
            with self.subTest(url=url):
                self.assertTrue(icons)
                for icon in icons:
                    self.assertEqual(icon.get("aria-hidden"), "true")

    def test_status_shown_without_actions(self):
        """A request that can no longer change still says what became of it."""
        last_week = self._hpe_day(0, weeks=-2)
        past = self._hpe_make_leave(
            self.employee_a, self.type_free, last_week, last_week, state="validate"
        )
        for leave, status in (
            (past, "Approved"),
            (self._own_leave(start=4, state="refuse"), "Refused"),
            (self._own_leave(start=4, state="cancel"), "Cancelled"),
        ):
            with self.subTest(status=status):
                [section] = self._tree(f"{PAGE}/{leave.id}").xpath(SECTION)
                self.assertFalse(section.xpath(".//form | .//button"))
                badges = section.xpath(".//*[contains(@class, 'badge')]")
                self.assertEqual([b.text_content().strip() for b in badges], [status])

    def test_scss_rules(self):
        path = "hr_portal_eg_leave/static/src/scss/hpe_time_off.scss"
        with file_open(path) as handle:
            source = re.sub(r"//[^\n]*|/\*.*?\*/", "", handle.read(), flags=re.S)
        self.assertIn(".o_hpe_time_off", source)
        for rule in (
            r"#[0-9a-fA-F]{3,8}\b",
            r"--bs-",
            r"\b(left|right)\b",
            r"btn-secondary",
        ):
            with self.subTest(rule=rule):
                self.assertNotRegex(source, rule)

    def test_narrow_select_has_room_for_its_text(self):
        """Two time fields in a row at 360 px: "Choose a time" needs 102 px, had 97."""
        with file_open("hr_portal_eg_leave/static/src/scss/hpe_time_off.scss") as file:
            phone = file.read().split("@media (max-width: 767.98px)")[1]
        self.assertRegex(
            phone.split("@media")[0],
            r"\.col-6 > \.form-select \{\s*padding-inline-end: 1\.75rem;",
        )
