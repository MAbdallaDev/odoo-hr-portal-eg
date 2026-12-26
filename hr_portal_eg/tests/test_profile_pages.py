import logging
import re
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from lxml import html

from odoo import Command, models
from odoo.tests import tagged
from odoo.tools.misc import format_date

from .common_profile import HpeProfileCommon, HpeProfileHttpCommon

HPE_PROFILE_MAX_QUERIES = 40
_logger = logging.getLogger(__name__)


def _class_xpath(class_name, prefix="//"):
    return (
        f"{prefix}*[contains(concat(' ', normalize-space(@class), ' '), "
        f"' {class_name} ')]"
    )


@tagged("post_install", "-at_install")
class TestProfilePages(HpeProfileHttpCommon):
    def test_profile_200(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertEqual(response.status_code, 200)

    def test_shows_own_values(self):
        response = self._hpe_get_page("/my/ess/profile")
        for text in (
            self.employee_a.name,
            "HPE Sales Rep",
            "emp.a@example.test",
            "+20 100 000 0001",
        ):
            self.assertIn(text, response.text)

    def test_no_cache_header(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_breadcrumb_and_title(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("My Profile", response.text)
        self.assertIn("Employee Self-Service", response.text)

    def test_managed_by_hr_note(self):
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn(
            "These details are managed by HR. To change them, please contact HR.",
            response.text,
        )

    def test_no_form_controls(self):
        response = self._hpe_get_page("/my/ess/profile")
        document = html.fromstring(response.text)
        section = document.get_element_by_id("hpe_profile")
        markup = html.tostring(section, encoding="unicode")
        for tag in ("<form", "<input", "<textarea", "<select", "<button"):
            self.assertNotIn(tag, markup)

    def test_empty_value_shows_not_set(self):
        self.employee_a.sudo().write({"mobile_phone": False})
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("Not set", response.text)

    def test_html_is_escaped(self):
        self.employee_a.sudo().write({"name": "<b>x</b>"})
        response = self._hpe_get_page("/my/ess/profile")
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", response.text)
        self.assertNotIn("<b>x</b>", response.text)

    def test_post_not_200(self):
        self._hpe_login("hpe_emp_a")
        response = self._hpe_post("/my/ess/profile", data={"name": "X"})
        self.assertIn(response.status_code, (400, 404, 405))
        self.assertNotEqual(self.employee_a.name, "X")

    def test_navigation_highlights_profile(self):
        response = self._hpe_get_page("/my/ess/profile")
        document = html.fromstring(response.text)
        navs = document.xpath(
            "//nav[contains(concat(' ', normalize-space(@class), ' '), ' o_hpe_nav ')]"
        )
        if not navs:
            raise unittest.SkipTest("spec 002 navigation is not installed yet")
        link = navs[0].xpath("a[@href='/my/ess/profile']")
        self.assertTrue(link)
        classes = (link[0].get("class") or "").split()
        self.assertIn("active", classes)
        self.assertEqual(link[0].get("aria-current"), "page")


@tagged("post_install", "-at_install")
class TestContractPage(HpeProfileHttpCommon):
    def _set_own_contract_dates(self, start, end):
        versions = (self.current_version | self.future_version).sudo()
        versions.with_context(sync_contract_dates=True).write(
            {"contract_date_start": start, "contract_date_end": end}
        )

    def _badges(self, document, label):
        return [
            badge
            for badge in document.xpath(
                _class_xpath("badge") + f"[contains(., '{label}')]"
            )
        ]

    def test_contract_200_no_store(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_shows_job_values(self):
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        card = document.get_element_by_id("hpe_contract_job")
        markup = html.tostring(card, encoding="unicode")
        for text in (
            "HPE Sales Rep",
            "HPE Sales",
            "HPE Manager Mia",
            "HPE Cairo HQ",
        ):
            self.assertIn(text, markup)

    def test_shows_schedule(self):
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        card = document.get_element_by_id("hpe_contract_schedule")
        markup = html.tostring(card, encoding="unicode")
        self.assertIn("08:00 - 12:00, 13:00 - 17:00", markup)
        self.assertIn("Sunday", markup)
        self.assertNotIn("HPE 40h", response.text)

    def test_shows_schedule_name_without_rows(self):
        calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Flex",
                "company_id": self.company_a.id,
                "schedule_type": "flexible",
                "hours_per_week": 37.5,
            }
        )
        self.current_version.sudo().write({"resource_calendar_id": calendar.id})
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        card = document.get_element_by_id("hpe_contract_schedule")
        markup = html.tostring(card, encoding="unicode")
        self.assertIn("HPE Flex", markup)
        self.assertIn("37.5", markup)
        self.assertNotIn("Monday", markup)
        self.assertNotIn("<table", markup)

    def test_shows_second_time(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        second_calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Second",
                "company_id": self.company_a.id,
                "attendance_ids": [
                    Command.create(
                        {
                            "name": "Sunday second",
                            "dayofweek": "6",
                            "hour_from": 10.0,
                            "hour_to": 18.0,
                            "day_period": "morning",
                        }
                    )
                ],
            }
        )
        self.calendar.sudo().write({"hpe_second_calendar_id": second_calendar.id})
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        card = document.get_element_by_id("hpe_contract_schedule")
        text = card.text_content()
        self.assertEqual(text.count("10:00 - 18:00"), 1)
        self.assertEqual(len(re.findall(r"\bor\b", text)), 1)

    def test_shows_contract_values(self):
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        card = document.get_element_by_id("hpe_contract_contract")
        markup = html.tostring(card, encoding="unicode")
        start = format_date(self.env, self.today - timedelta(days=400))
        trial = format_date(self.env, self.today - timedelta(days=300))
        for text in ("Permanent", start, "Open-ended", trial, "Active"):
            self.assertIn(text, markup)
        self.assertTrue(self._badges(document, "Active"))

    def test_other_versions_absent(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        for text in (
            self.HPE_MARKERS["old_job_title"],
            self.HPE_MARKERS["future_job_title"],
            "7,311",
            "9,477",
        ):
            self.assertNotIn(text, response.text)

    def test_wage_row_absent_by_default(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('id="hpe_contract_wage"', response.text)
        self.assertNotIn("Monthly gross wage", response.text)
        self.assertNotIn("5,233", response.text)

    def test_wage_row_present_when_on(self):
        self._hpe_set_show_wage(self.company_a, True)
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        rows = document.xpath("//*[@id='hpe_contract_wage']")
        self.assertEqual(len(rows), 1)
        markup = html.tostring(rows[0], encoding="unicode")
        self.assertIn("Monthly gross wage", markup)
        self.assertIn("5,233.00", markup)

    def test_empty_state_without_version(self):
        empty = self.employee_a._hpe_empty_contract_values()
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_contract_values", return_value=empty):
            response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertIn("No contract information", response.text)
        self.assertIn(
            "HR has not recorded your job and contract details yet.",
            response.text,
        )

    def test_ended_status_badge(self):
        today = self.employee_a._hpe_today()
        self._set_own_contract_dates(
            today - timedelta(days=30), today - timedelta(days=1)
        )
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        badges = self._badges(document, "Ended")
        self.assertTrue(badges)
        classes = (badges[0].get("class") or "").split()
        self.assertIn("text-bg-secondary", classes)

    def test_upcoming_status_badge(self):
        today = self.employee_a._hpe_today()
        self._set_own_contract_dates(today + timedelta(days=1), False)
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        badges = self._badges(document, "Not started yet")
        self.assertTrue(badges)
        classes = (badges[0].get("class") or "").split()
        self.assertIn("text-bg-warning", classes)

    def test_no_form_controls(self):
        response = self._hpe_get_page("/my/ess/contract")
        document = html.fromstring(response.text)
        section = document.get_element_by_id("hpe_contract")
        markup = html.tostring(section, encoding="unicode")
        for tag in ("<form", "<input", "<textarea", "<select", "<button"):
            self.assertNotIn(tag, markup)

    def test_manager_contact_not_shown(self):
        response = self._hpe_get_page("/my/ess/contract")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.HPE_MARKERS["manager_email"], response.text)
        self.assertNotIn(self.HPE_MARKERS["manager_work_phone"], response.text)

    def test_query_params_ignored(self):
        response = self._hpe_get_page(
            "/my/ess/contract"
            f"?employee_id={self.employee_b.id}"
            f"&version_id={self.old_version.id}"
        )
        self.assertEqual(response.status_code, 200)
        for text in ("HPE Sales Rep", "HPE Manager Mia", "HPE Cairo HQ"):
            self.assertIn(text, response.text)
        for text in (
            self.HPE_MARKERS["employee_b_name"],
            self.HPE_MARKERS["old_job_title"],
        ):
            self.assertNotIn(text, response.text)

    def test_ahmed_sees_own_contract(self):
        dept_b = self.env["hr.department"].create(
            {"name": "HPE Cyd Dept", "company_id": self.company_b.id}
        )
        self.employee_c.sudo().write(
            {
                "job_title": "HPE Cyd Analyst",
                "department_id": dept_b.id,
                "contract_date_start": self.today - timedelta(days=10),
                "contract_date_end": False,
                "trial_date_end": False,
            }
        )
        response = self._hpe_get_page("/my/ess/contract", login="hpe_emp_c")
        self.assertEqual(response.status_code, 200)
        for text in ("HPE Cyd Analyst", "HPE Cyd Dept"):
            self.assertIn(text, response.text)
        for text in (
            "HPE Sales Rep",
            "HPE Sales",
            "HPE Manager Mia",
            "HPE Cairo HQ",
            "HPE Employee A",
            "HPE 40h",
        ):
            self.assertNotIn(text, response.text)


@tagged("post_install", "-at_install")
class TestDepartmentPage(HpeProfileHttpCommon):
    def test_department_200(self):
        response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)

    def test_lists_members(self):
        response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)
        document = html.fromstring(response.text)
        section = document.get_element_by_id("hpe_department")
        markup = html.tostring(section, encoding="unicode")
        for text in (
            "HPE Employee A",
            "HPE Colleague Col",
            "Account Manager",
            "HPE Sales",
            "HPE Manager Mia",
        ):
            self.assertIn(text, markup)
        items = document.xpath("//*[@id='hpe_department_members']/li")
        self.assertEqual(len(items), 2)
        me_items = [item for item in items if "HPE Employee A" in item.text_content()]
        self.assertEqual(len(me_items), 1)
        badges = me_items[0].xpath(_class_xpath("badge", prefix=".//"))
        self.assertEqual(len(badges), 1)
        self.assertEqual(badges[0].text_content().strip(), "You")
        classes = (badges[0].get("class") or "").split()
        for class_name in ("badge", "text-bg-primary", "ms-2"):
            self.assertIn(class_name, classes)
        colleague_items = [
            item for item in items if "HPE Colleague Col" in item.text_content()
        ]
        self.assertEqual(len(colleague_items), 1)
        self.assertNotIn("You", colleague_items[0].text_content())

    def test_other_department_absent(self):
        response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)
        for key in ("employee_b_name", "employee_d_name", "employee_c_name"):
            self.assertNotIn(self.HPE_MARKERS[key], response.text, key)

    def test_colleague_contact_absent(self):
        response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)
        for key in (
            "colleague_email",
            "colleague_work_phone",
            "colleague_private_phone",
        ):
            self.assertNotIn(self.HPE_MARKERS[key], response.text, key)

    def test_truncated_line(self):
        with patch(
            "odoo.addons.hr_portal_eg.tools.profile.HPE_DEPARTMENT_MEMBERS_LIMIT",
            1,
        ):
            response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Showing 1 of 2 colleagues.", response.text)

    def test_empty_state_without_department(self):
        self.current_version.sudo().write({"department_id": False})
        response = self._hpe_get_page("/my/ess/department")
        self.assertEqual(response.status_code, 200)
        self.assertIn("No department", response.text)
        self.assertIn(
            "You are not assigned to a department yet.",
            response.text,
        )

    def test_no_form_controls(self):
        response = self._hpe_get_page("/my/ess/department")
        document = html.fromstring(response.text)
        section = document.get_element_by_id("hpe_department")
        markup = html.tostring(section, encoding="unicode")
        for tag in ("<form", "<input", "<textarea", "<select", "<button"):
            self.assertNotIn(tag, markup)


@tagged("post_install", "-at_install")
class TestProfileTemplates(HpeProfileCommon):
    VIEW_XML_IDS = (
        "hr_portal_eg.portal_hpe_profile",
        "hr_portal_eg.portal_hpe_contract",
        "hr_portal_eg.portal_hpe_contract_sheet",
        "hr_portal_eg.report_hpe_contract",
        "hr_portal_eg.portal_hpe_department",
        "hr_portal_eg.portal_hpe_info_row",
    )
    PHYSICAL_PATTERN = re.compile(
        r"\b(?:ml|mr|pl|pr)-[0-9]"
        r"|text-left|text-right|float-left|float-right"
        r"|border-left|border-right|rounded-left|rounded-right"
    )

    def _archs(self):
        for xml_id in self.VIEW_XML_IDS:
            view = self.env.ref(xml_id)
            self.assertTrue(view.arch_db, xml_id)
            yield xml_id, view.arch_db

    def test_templates_exist(self):
        for xml_id in self.VIEW_XML_IDS:
            with self.subTest(xml_id=xml_id):
                view = self.env.ref(xml_id)
                self.assertTrue(view.arch_db, xml_id)

    def test_no_physical_direction_classes(self):
        for xml_id, arch in self._archs():
            with self.subTest(xml_id=xml_id):
                self.assertIsNone(self.PHYSICAL_PATTERN.search(arch))

    def test_no_inline_style_or_script(self):
        for xml_id, arch in self._archs():
            with self.subTest(xml_id=xml_id):
                self.assertNotIn("style=", arch.lower())
                self.assertNotIn("<script", arch.lower())

    def test_output_is_escaped(self):
        for xml_id, arch in self._archs():
            with self.subTest(xml_id=xml_id):
                self.assertNotIn("t-raw", arch)
                self.assertNotIn("t-esc", arch)
                self.assertNotIn("|safe", arch)
                self.assertNotIn("Markup", arch)
                # These two show their values through the template of the sheet.
                if not xml_id.endswith(("portal_hpe_contract", "report_hpe_contract")):
                    self.assertIn("t-out", arch)

    def test_no_form_in_arch(self):
        for xml_id, arch in self._archs():
            with self.subTest(xml_id=xml_id):
                lowered = arch.lower()
                for tag in ("<form", "<input", "<button"):
                    self.assertNotIn(tag, lowered, tag)

    def _assert_plain(self, value):
        if isinstance(value, dict):
            for item in value.values():
                self._assert_plain(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                self._assert_plain(item)
        else:
            self.assertNotIsInstance(value, models.BaseModel)

    def test_values_not_records(self):
        from ..controllers.portal import HrPortal
        from ..controllers.profile import HrPortalProfile

        captured = []

        def capture(controller, template, values, page_key):
            captured.append((page_key, values))
            return None

        fake_request = SimpleNamespace(env=self.env(user=self.user_a))
        with (
            patch(
                "odoo.addons.hr_portal_eg.controllers.portal.request",
                fake_request,
            ),
            patch(
                "odoo.addons.hr_portal_eg.controllers.profile.request",
                fake_request,
            ),
            patch.object(HrPortal, "_hpe_render", new=capture),
        ):
            controller = HrPortalProfile()
            controller.hpe_profile()
            controller.hpe_contract()
            controller.hpe_department()

        self.assertEqual(
            [page_key for page_key, _values in captured],
            ["profile", "contract", "department"],
        )
        for page_key, values in captured:
            with self.subTest(page_key=page_key):
                self.assertIn("employee", values)
                self.assertEqual(values["employee"].id, self.employee_a.id)
                for key, value in values.items():
                    if key == "employee":
                        continue
                    with self.subTest(page_key=page_key, key=key):
                        self._assert_plain(value)


@tagged("post_install", "-at_install")
class TestProfileQueries(HpeProfileHttpCommon):
    def _check_page_queries(self, path, wage=None):
        if wage is not None:
            self._hpe_set_show_wage(self.company_a, wage)
        warmup = self.url_open(path, allow_redirects=False)
        self.assertEqual(warmup.status_code, 200)
        with self.assertQueryCount(HPE_PROFILE_MAX_QUERIES):
            before = self.cr.sql_log_count
            response = self.url_open(path, allow_redirects=False)
            count = self.cr.sql_log_count - before
        self.assertEqual(response.status_code, 200)
        _logger.info(
            "HPE_PROFILE_QUERY_COUNT path=%s wage=%s count=%s", path, wage, count
        )

    def test_query_budget_per_page(self):
        self._hpe_login("hpe_emp_a")
        for path, wage in (
            ("/my/ess/profile", None),
            ("/my/ess/contract", False),
            ("/my/ess/contract", True),
            ("/my/ess/department", None),
        ):
            with self.subTest(path=path, wage=wage):
                self._check_page_queries(path, wage=wage)


@tagged("post_install", "-at_install")
class TestProfileDesign(HpeProfileHttpCommon):
    PAGES = (
        ("hpe_profile", "/my/ess/profile"),
        ("hpe_contract", "/my/ess/contract"),
        ("hpe_department", "/my/ess/department"),
    )

    def _document(self, path):
        response = self._hpe_get_page(path)
        self.assertEqual(response.status_code, 200)
        return html.fromstring(response.text)

    def _section_markup(self, document, section_id):
        section = document.get_element_by_id(section_id)
        self.assertIsNotNone(section, section_id)
        return html.tostring(section, encoding="unicode")

    def test_text_values_in_bdi(self):
        self._hpe_login("hpe_emp_a")
        profile = self.employee_a._hpe_profile_values()
        contract = self.employee_a._hpe_contract_values()
        department = self.employee_a._hpe_department_values()
        department_entries = [
            ("department", department["department"]),
            ("manager", department["manager"]),
        ]
        for index, member in enumerate(department["members"]):
            department_entries.append((f"member_name_{index}", member["name"]))
            department_entries.append(
                (f"member_job_title_{index}", member["job_title"])
            )
        expected = {
            "/my/ess/profile": [
                ("name", profile["name"]),
                ("job_title", profile["job_title"]),
                ("department", profile["department"]),
                ("company", profile["company"]),
            ],
            "/my/ess/contract": [
                ("job_title", contract["job_title"]),
                ("department", contract["department"]),
                ("manager", contract["manager"]),
                ("work_location", contract["work_location"]),
            ],
            "/my/ess/department": department_entries,
        }
        for path, entries in expected.items():
            document = self._document(path)
            bdi_texts = [
                element.text_content().strip() for element in document.xpath("//bdi")
            ]
            for field, value in entries:
                with self.subTest(page=path, field=field):
                    self.assertIn(value, bdi_texts)

    def test_dates_hours_phones_ltr(self):
        self._hpe_login("hpe_emp_a")
        profile = self.employee_a._hpe_profile_values()
        contract = self.employee_a._hpe_contract_values()
        expected = {
            "/my/ess/profile": (
                ("work_phone", profile["work_phone"]),
                ("mobile_phone", profile["mobile_phone"]),
            ),
            "/my/ess/contract": (
                ("contract_start", contract["contract_start"]),
                ("trial_end", contract["trial_end"]),
                ("schedule_hours_per_week", contract["schedule_hours_per_week"]),
                *(
                    (f"row_{index}_hours", row["hours"])
                    for index, row in enumerate(contract["schedule_rows"])
                ),
            ),
        }
        for path, entries in expected.items():
            document = self._document(path)
            ltr_texts = [
                element.text_content().strip()
                for element in document.xpath("//bdi[@dir='ltr']")
            ]
            for field, value in entries:
                with self.subTest(page=path, field=field):
                    self.assertIn(value, ltr_texts)

    def test_decorative_icons_aria_hidden(self):
        self._hpe_login("hpe_emp_a")
        for _section_id, path in self.PAGES:
            document = self._document(path)
            icons = document.xpath(
                "//*[contains(concat(' ', normalize-space(@class), ' '), "
                "' o_hpe_page ')]//*[contains(concat(' ', "
                "normalize-space(@class), ' '), ' fa ')]"
            )
            with self.subTest(page=path):
                self.assertTrue(icons)
                for icon in icons:
                    self.assertEqual(icon.get("aria-hidden"), "true")

    def test_no_links_in_page_sections(self):
        self._hpe_login("hpe_emp_a")
        for section_id, path in self.PAGES:
            with self.subTest(page=path, state="normal"):
                section = self._document(path).get_element_by_id(section_id)
                links = [link.get("href") for link in section.xpath(".//a")]
                allowed = ["/my/ess/contract/pdf"] if path.endswith("contract") else []
                self.assertEqual(links, allowed)
        empty_contract = self.employee_a._hpe_empty_contract_values()
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_contract_values", return_value=empty_contract):
            markup = self._section_markup(
                self._document("/my/ess/contract"), "hpe_contract"
            )
        with self.subTest(page="/my/ess/contract", state="empty"):
            self.assertNotIn("<a ", markup)
        self.current_version.sudo().write({"department_id": False})
        markup = self._section_markup(
            self._document("/my/ess/department"), "hpe_department"
        )
        with self.subTest(page="/my/ess/department", state="empty"):
            self.assertNotIn("<a ", markup)

    def test_blocks_are_cards(self):
        self._hpe_login("hpe_emp_a")
        contract = self._document("/my/ess/contract")
        department = self._document("/my/ess/department")
        for document, element_id in (
            (contract, "hpe_contract_job"),
            (contract, "hpe_contract_schedule"),
            (contract, "hpe_contract_contract"),
            (department, "hpe_department_members"),
        ):
            with self.subTest(element_id=element_id):
                element = document.get_element_by_id(element_id)
                self.assertIsNotNone(element)
                classes = (element.get("class") or "").split()
                in_card = "card" in classes or bool(
                    element.xpath(
                        "ancestor::*[contains(concat(' ', "
                        "normalize-space(@class), ' '), ' card ')]"
                    )
                )
                self.assertTrue(in_card, element_id)

    def test_info_rows_stack_then_sit_beside(self):
        self._hpe_login("hpe_emp_a")
        for section_id, path in self.PAGES:
            document = self._document(path)
            section = document.get_element_by_id(section_id)
            labels = section.xpath(
                ".//dt[contains(concat(' ', normalize-space(@class), ' '), "
                "' col-sm-4 ')]"
            )
            with self.subTest(page=path):
                self.assertTrue(labels)
                for label in labels:
                    value = label.getnext()
                    self.assertIsNotNone(value)
                    self.assertEqual(value.tag, "dd")
                    self.assertIn("col-sm-8", (value.get("class") or "").split())
            values = section.xpath(
                ".//dd[contains(concat(' ', normalize-space(@class), ' '), "
                "' col-sm-8 ')]"
            )
            for value in values:
                with self.subTest(page=path, value=value.text_content().strip()):
                    label = value.getprevious()
                    self.assertIsNotNone(label)
                    self.assertEqual(label.tag, "dt")
                    self.assertIn("col-sm-4", (label.get("class") or "").split())

    def test_identity_labels_visually_hidden(self):
        document = self._document("/my/ess/profile")
        labels = document.xpath(
            "//*[contains(concat(' ', normalize-space(@class), ' '), "
            "' o_hpe_identity ')]//dt"
        )
        self.assertEqual(
            [label.text_content().strip() for label in labels],
            ["Name", "Job title"],
        )
        for label in labels:
            with self.subTest(label=label.text_content().strip()):
                self.assertIn("visually-hidden", (label.get("class") or "").split())

    def test_week_boxes_markup(self):
        document = self._document("/my/ess/contract")
        weeks = document.xpath(
            _class_xpath("o_hpe_week") + "[ancestor::*[@id='hpe_contract_schedule']]"
        )
        self.assertEqual(len(weeks), 1)
        self.assertEqual(len(weeks[0].xpath("./tbody/tr")), 5)
        calendar = self.env["resource.calendar"].create(
            {
                "name": "HPE Flex Design",
                "company_id": self.company_a.id,
                "schedule_type": "flexible",
                "hours_per_week": 37.5,
            }
        )
        self.current_version.sudo().write({"resource_calendar_id": calendar.id})
        document = self._document("/my/ess/contract")
        self.assertFalse(
            document.xpath(
                _class_xpath("o_hpe_week")
                + "[ancestor::*[@id='hpe_contract_schedule']]"
            )
        )

    def test_scss_rules(self):
        scss_path = (
            Path(__file__).resolve().parents[1] / "static/src/scss/hpe_portal.scss"
        )
        source = scss_path.read_text()
        source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
        lines = [re.sub(r"//.*$", "", line) for line in source.splitlines()]
        rules = "\n".join(lines)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", rules), "hex colour")
        self.assertNotIn("--bs-", rules)
        self.assertNotIn("btn-secondary", rules)
        self.assertIsNone(re.search(r"--secondary(?![\w-])", rules), "secondary colour")
        self.assertIsNone(re.search(r"\b(?:left|right)\b", rules), "physical direction")
        # The links are 44 px high: center the separators and the page name on them.
        self.assertRegex(
            rules,
            r"\.breadcrumb-item\s*\{\s*display:\s*flex;\s*align-items:\s*center",
        )
