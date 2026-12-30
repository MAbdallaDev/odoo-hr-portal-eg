"""My Contract as one sheet, and the same sheet as a PDF (spec 018, C-16)."""

import base64
import json
import logging
import re
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from lxml import html
from PIL import Image

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import mute_logger
from odoo.tools.misc import format_date
from odoo.tools.pdf import PdfFileReader

from ..tools.validation import HpeUserError
from .common_profile import HpeProfileHttpCommon
from .translation_helpers import HpeArabicMixin

PAGE = "/my/ess/contract"
PDF = "/my/ess/contract/pdf"
FAKE_PDF = b"%PDF-1.4 fake"
ENGINE = "odoo.addons.base.models.ir_actions_report"
MODEL_LOGGER = "odoo.addons.hr_portal_eg.models.hr_employee_profile"
FAILED = "The PDF could not be created. Please try again later or contact HR."
PARTS = ["1. Parties", "2. Job", "3. Contract period", "4. Working hours"]
ARABIC_PARTS = [
    "أولًا: طرفا العقد",
    "ثانيًا: الوظيفة",
    "ثالثًا: مدة العقد",
    "رابعًا: مواعيد العمل",
]
NOTE = (
    "For information only. Taken from HR data; it does not replace the signed contract."
)


def words(node):
    return " ".join(node.text_content().split())


class HpeContractSheetMixin(HpeArabicMixin):
    def setUp(self):
        super().setUp()
        self.rendered = []
        self.engine_result = FAKE_PDF

    def _sheet(self, text):
        """The sheet of a page or of the HTML of the PDF."""
        [sheet] = html.fromstring(text).find_class("o_hpe_sheet")
        return sheet

    def _parts(self, sheet):
        return [words(title) for title in sheet.xpath(".//h4")]

    def _fake_engine(self):
        """Keep the HTML that Odoo would give to wkhtmltopdf."""

        def run(report, bodies, **_kwargs):
            self.rendered.extend(str(body) for body in bodies)
            if isinstance(self.engine_result, Exception):
                raise self.engine_result
            return self.engine_result

        return patch.object(
            type(self.env["ir.actions.report"]), "_run_wkhtmltopdf", run
        )

    def _pdf_html(self, path=PDF, login="hpe_emp_a"):
        """Download the PDF as this user and return the HTML behind it."""
        self.rendered.clear()
        with self._fake_engine():
            response = self._hpe_get_page(path, login=login)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, FAKE_PDF)
        [document] = self.rendered
        return document

    def _set_logo(self, image_format):
        if (
            image_format == "WEBP"
        ):  # Odoo stores it as it is, Pillow cannot write it here
            content = b"RIFF\x1a\x00\x00\x00WEBPVP8L\x0d\x00\x00\x00/\x00\x00\x00"
        elif image_format == "SVG":
            content = b'<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>'
        else:
            image = BytesIO()
            Image.new("RGB", (40, 40), (10, 90, 160)).save(image, image_format)
            content = image.getvalue()
        self.company_a.logo = base64.b64encode(content)


@tagged("post_install", "-at_install")
class TestContractSheet(HpeContractSheetMixin, HpeProfileHttpCommon):
    def test_parts_in_order(self):
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        self.assertEqual(self._parts(sheet), PARTS)
        [title] = sheet.xpath(".//h3")
        self.assertEqual(words(title), "Employment contract details")
        parties = words(sheet.get_element_by_id("hpe_contract_parties"))
        self.assertIn(self.company_a.name, parties)
        self.assertIn("HPE Employee A", parties)
        text = words(sheet)
        self.assertIn(format_date(self.env, self.employee_a._hpe_today()), text)
        self.assertIn(NOTE, text)

    def test_download_button(self):
        document = html.fromstring(self._hpe_get_page(PAGE).text)
        [button] = document.xpath(f"//a[@href='{PDF}']")
        self.assertEqual(words(button), "Download PDF")

    def test_wage_part_only_when_shown(self):
        self.assertNotIn("wage", self._hpe_get_page(PAGE).text.lower())
        self._hpe_set_show_wage(self.company_a, True)
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        self.assertEqual(self._parts(sheet), [*PARTS, "5. Wage"])
        # Switched on, but no wage recorded: no empty part either.
        self.current_version.sudo().wage = 0
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        self.assertEqual(self._parts(sheet), PARTS)

    def test_week_is_a_table(self):
        self.calendar.sudo().hpe_second_calendar_id = self.env[
            "resource.calendar"
        ].create(
            {
                "name": "HPE Second",
                "company_id": self.company_a.id,
                "attendance_ids": [
                    Command.create(
                        {
                            "name": "Sunday",
                            "dayofweek": "6",
                            "hour_from": 10,
                            "hour_to": 18,
                            "day_period": "morning",
                        }
                    )
                ],
            }
        )
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        [table] = sheet.find_class("o_hpe_week")
        rows = [[words(cell) for cell in row] for row in table.xpath(".//tr")]
        self.assertEqual(rows[0], ["Day", "Hours"])
        self.assertEqual(
            rows[1], ["Sunday", "08:00 - 12:00, 13:00 - 17:00 or 10:00 - 18:00"]
        )
        self.assertEqual(rows[2], ["Monday", "08:00 - 12:00, 13:00 - 17:00"])
        self.assertEqual(len(rows), 6)

    def test_logo_or_initials(self):
        self.company_a.name = "Nile Heights Developments"
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        self.assertFalse(sheet.xpath(".//img"))
        [mark] = sheet.find_class("o_hpe_sheet_mark")
        self.assertEqual((words(mark), mark.get("aria-hidden")), ("NH", "true"))
        self._set_logo("PNG")
        sheet = self._sheet(self._hpe_get_page(PAGE).text)
        [logo] = sheet.xpath(".//img")
        self.assertEqual(logo.get("src"), f"/logo.png?company={self.company_a.id}")
        self.assertFalse(sheet.find_class("o_hpe_sheet_mark"))

    def test_empty_state_has_no_button(self):
        empty = self.employee_a._hpe_empty_contract_values()
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_contract_values", return_value=empty):
            text = self._hpe_get_page(PAGE).text
        self.assertIn("No contract information", text)
        self.assertNotIn(PDF, text)
        self.assertFalse(html.fromstring(text).find_class("o_hpe_sheet"))

    def test_arabic_page(self):
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        text = self._hpe_get_page(f"/ar{PAGE}").text
        sheet = self._sheet(text)
        self.assertEqual(self._parts(sheet), ARABIC_PARTS)
        self.assertIn("بيانات عقد العمل", words(sheet))
        self.assertIn("تحميل PDF", words(html.fromstring(text)))
        self.assertEqual(html.fromstring(text).get("dir"), "rtl")


@tagged("post_install", "-at_install")
class TestContractPdf(HpeContractSheetMixin, HpeProfileHttpCommon):
    def test_same_values_as_the_page(self):
        page = self._sheet(self._hpe_get_page(PAGE).text)
        document = self._sheet(self._pdf_html())
        self.assertEqual(words(document), words(page))
        for value in ("HPE Sales Rep", "HPE Manager Mia", "Permanent", "Active"):
            self.assertIn(value, words(document))

    def test_wage_follows_the_setting(self):
        self.assertNotIn("wage", self._pdf_html().lower())
        self._hpe_set_show_wage(self.company_a, True)
        document = self._pdf_html()
        self.assertEqual(self._parts(self._sheet(document))[-1], "5. Wage")
        self.assertEqual(document.count("5,233.00"), 1)

    def test_languages(self):
        document = html.fromstring(self._pdf_html())
        self.assertEqual((document.get("lang"), document.get("dir")), ("en-US", "ltr"))
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        text = self._pdf_html(f"/ar{PDF}")
        document = html.fromstring(text)
        self.assertEqual(document.get("dir"), "rtl")
        self.assertTrue(document.get("lang").startswith("ar"))
        sheet = self._sheet(text)
        self.assertEqual(self._parts(sheet), ARABIC_PARTS)
        self.assertIn("بيانات عقد العمل", words(sheet))
        self.assertIn("ولا يغني عن نسخة العقد الموقّعة", words(sheet))
        # Hours, dates and numbers keep their direction in the old engine.
        [hours] = sheet.xpath("(.//table//td)[1]/bdi")
        self.assertEqual(hours.get("dir"), "ltr")
        style = document.xpath("string(//style)")
        self.assertRegex(style, r"bdi\s*\{[^}]*display:\s*inline-block")
        self.assertRegex(style, r"bdi\[dir=.ltr.\]\s*\{[^}]*direction:\s*ltr")

    def test_document_loads_nothing(self):
        """The engine gets one complete page: no address of a server in it."""
        self._set_logo("PNG")
        document = html.fromstring(self._pdf_html())
        self.assertFalse(document.xpath("//script | //link | //base | //iframe"))
        [source] = document.xpath("//@src")
        self.assertTrue(source.startswith("data:image/"))
        self.assertNotIn("url(", document.xpath("string(//style)"))
        self.assertNotIn("Cairo", document.xpath("string(//style)"))

    def test_arabic_document_brings_its_font(self):
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        style = html.fromstring(self._pdf_html(f"/ar{PDF}")).xpath("string(//style)")
        urls = re.findall(r'url\("([^"]*)"\)', style)
        self.assertEqual(len(urls), 2)
        for url in urls:
            self.assertTrue(url.startswith("data:font/ttf;base64,AAEAAA"), url[:40])

    def test_headers_and_file_name(self):
        with self._fake_engine():
            response = self._hpe_get_page(PDF)
        self.assertEqual(response.headers["Content-Type"], "application/pdf")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        today = self.employee_a._hpe_today().isoformat()
        disposition = response.headers["Content-Disposition"]
        self.assertTrue(disposition.startswith("attachment"))
        self.assertEqual(
            re.findall(r"[\w-]+\.pdf", disposition)[0],
            f"contract-details-{today}.pdf",
        )

    def test_real_pdf(self):
        if self.env["ir.actions.report"].get_wkhtmltopdf_state() == "install":
            self.skipTest("wkhtmltopdf is not installed")
        self._hpe_arabic_setup(["hr_portal_eg"], self.user_a)
        self._set_logo("PNG")
        response = self._hpe_get_page(f"/ar{PDF}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertGreater(len(response.content), 5_000)
        self.assertLess(len(response.content), 1_000_000)
        self.assertEqual(PdfFileReader(BytesIO(response.content)).getNumPages(), 1)

    def test_failure_shows_message(self):
        for result in (
            UserError("Wkhtmltopdf failed"),
            FileNotFoundError("wkhtmltopdf"),
            b"",
            b"<html>not a pdf</html>",
        ):
            with self.subTest(result=result):
                self.engine_result = result
                with self._fake_engine(), mute_logger(MODEL_LOGGER):
                    response = self._hpe_get_page(PDF)
                self.assertEqual(response.status_code, 303)
                self.assertURLEqual(
                    response.headers["Location"],
                    f"{PAGE}?hpe_notice=contract_pdf_failed",
                )
                page = self.url_open(response.headers["Location"])
                self.assertEqual(page.status_code, 200)
                [alert] = html.fromstring(page.text).find_class("alert-danger")
                self.assertEqual(words(alert), FAILED)

    def test_without_version(self):
        empty = self.employee_a._hpe_empty_contract_values()
        model = type(self.env["hr.employee"])
        with (
            patch.object(model, "_hpe_contract_values", return_value=empty),
            self._fake_engine(),
        ):
            response = self._hpe_get_page(PDF)
        self.assertEqual(response.status_code, 303)
        self.assertURLEqual(response.headers["Location"], PAGE)
        self.assertFalse(self.rendered)

    def test_logo_formats(self):
        for image_format, drawn in (
            ("PNG", True),
            ("JPEG", True),
            ("WEBP", False),
            ("SVG", False),
        ):
            with self.subTest(format=image_format):
                self._set_logo(image_format)
                sheet = self._sheet(self._pdf_html())
                self.assertEqual(bool(sheet.xpath(".//img")), drawn)
                self.assertEqual(bool(sheet.find_class("o_hpe_sheet_mark")), not drawn)


@tagged("post_install", "-at_install", "hpe_security")
class TestContractPdfSecurity(HpeContractSheetMixin, HpeProfileHttpCommon):
    REPORT = "hr_portal_eg.report_hpe_contract"
    # Values of the contract of employee A, in every form in which they could leak.
    SECRETS = ("HPE Sales Rep", "HPE Manager Mia", "5,233", "5233", "%PDF")

    def _assert_no_contract(self, response):
        for secret in self.SECRETS:
            self.assertNotIn(secret, response.text)
        self.assertNotIn("pdf", response.headers.get("Content-Type", ""))

    def test_other_people(self):
        self.assertRedirectsToLogin(PDF)
        no_access = self._hpe_new_user("hpe_no_access", "base.group_portal")
        self._hpe_new_employee("HPE No Access", no_access).hpe_portal_enabled = False
        with self._fake_engine():
            for login in ("hpe_customer", "hpe_no_access"):
                with self.subTest(login=login):
                    response = self._hpe_get_page(PDF, login=login)
                    self.assertEqual(response.status_code, 303)
                    self.assertURLEqual(
                        response.headers["Location"], "/my?hpe_notice=no_access"
                    )
        self.assertFalse(self.rendered)
        # Access taken away while logged in.
        self._hpe_login("hpe_emp_a")
        self.employee_a.hpe_portal_enabled = False
        with self._fake_engine():
            response = self.url_open(PDF, allow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertFalse(self.rendered)

    def test_values_of_the_request_ignored(self):
        own = self._pdf_html()
        context = json.dumps(
            {"uid": 1, "lang": "ar_001", "active_ids": [self.employee_b.id]}
        )
        forged = self._pdf_html(
            f"{PDF}?employee_id={self.employee_b.id}&docids={self.employee_b.id}"
            f"&version_id={self.old_version.id}&report_type=html&context={context}"
        )
        self.assertEqual(words(self._sheet(forged)), words(self._sheet(own)))
        self.assertHpeNotFound(f"{PDF}/{self.employee_b.id}")

    def test_second_company(self):
        self.employee_c.sudo().wage = 6611.0
        self._hpe_set_show_wage(self.company_b, True)
        document = words(self._sheet(self._pdf_html(login="hpe_emp_c")))
        self.assertIn(self.company_b.name, document)
        self.assertIn(self.employee_c.name, document)
        self.assertIn("6,611.00", document)
        for text in ("HPE Employee A", "HPE Sales Rep", self.company_a.name):
            self.assertNotIn(text, document)
        document = words(self._sheet(self._pdf_html()))
        for text in (self.employee_c.name, "6,611", self.company_b.name):
            self.assertNotIn(text, document)

    def test_model_refuses_other_employees(self):
        """The model checks the owner itself (project brief, rule 10)."""
        for user, employee in (
            (self.user_b, self.employee_a),
            (self.user_c, self.employee_a),
            (self.user_customer, self.employee_a),
            (self.env.ref("base.public_user"), self.employee_a),
            (self.user_a, self.employee_c),
        ):
            for method in ("_hpe_contract_document", "_hpe_contract_pdf"):
                with (
                    self.subTest(user=user.login, method=method),
                    self._fake_engine(),
                    self.assertRaises(AccessError),
                ):
                    getattr(employee.with_user(user), method)()
        self.assertFalse(self.rendered)

    def test_generic_report_routes(self):
        self._hpe_set_show_wage(self.company_a, True)
        ids = f"{self.employee_a.id},{self.employee_b.id}"
        context = '{"uid":2,"force_report_rendering":true}'
        paths = [
            f"/report/{converter}/{name}{docids}{query}"
            for converter in ("html", "pdf", "text")
            for name in (self.REPORT, "hr_portal_eg.portal_hpe_contract_sheet")
            for docids in ("", f"/{self.employee_a.id}", f"/{ids}")
            for query in ("", f"?context={context}")
        ]
        paths.extend(
            f'/report/download?data=["/report/pdf/{self.REPORT}{docids}","qweb-pdf"]'
            for docids in ("", f"/{self.employee_a.id}")
        )
        loggers = ("odoo.http", "odoo.addons.web.controllers.report")
        for login in ("hpe_emp_a", "hpe_emp_b", "hpe_emp_c", "hpe_customer"):
            self._hpe_login(login)
            for path in paths:
                with self.subTest(login=login, path=path), mute_logger(*loggers):
                    self._assert_no_contract(self.url_open(path))
        self.logout()
        for path in paths[:2]:
            self.assertRedirectsToLogin(path)

    def test_no_report_record(self):
        """Without a record Odoo's report routes have nothing to print (D18)."""
        reports = self.env["ir.actions.report"].search(
            [("report_name", "=like", "hr_portal_eg%")]
        )
        self.assertFalse(reports)
        self.assertNotIn(f"report.{self.REPORT}", self.env)

    def test_hostile_values_escaped(self):
        hostile = '<script>alert(1)</script>"><img src=x onerror=alert(1)>'
        self.employee_a.sudo().name = hostile
        self.manager.sudo().name = hostile
        self.company_a.name = hostile
        self.location.sudo().name = hostile
        text = self._pdf_html()
        document = html.fromstring(text)
        self.assertFalse(document.xpath("//script | //img | //@onerror"))
        self.assertEqual(text.count("&lt;script&gt;alert(1)"), 5)

    def test_nothing_in_logs(self):
        self._hpe_set_show_wage(self.company_a, True)
        self.engine_result = UserError("HPE Sales Rep 5,233.00")
        self._hpe_login("hpe_emp_a")
        with self._fake_engine(), self.assertLogs(level=logging.DEBUG) as logs:
            response = self.url_open(PDF, allow_redirects=False)
        self.assertEqual(response.status_code, 303)
        ours = [line for line in logs.output if MODEL_LOGGER in line]
        self.assertEqual(len(ours), 1)
        self.assertIn("UserError", ours[0])
        for line in logs.output:
            for secret in ("HPE Sales Rep", "5,233"):
                self.assertNotIn(secret, line)

    def test_failure_is_our_own_error(self):
        self.engine_result = OSError("disk")
        employee = self.employee_a.with_user(self.user_a)
        with (
            self._fake_engine(),
            mute_logger(MODEL_LOGGER),
            self.assertRaises(HpeUserError) as caught,
        ):
            employee._hpe_contract_pdf()
        self.assertEqual(str(caught.exception), FAILED)

    def test_private_methods_not_callable(self):
        for method in (
            "_hpe_contract_sheet_values",
            "_hpe_contract_logo",
            "_hpe_contract_document",
            "_hpe_contract_pdf",
        ):
            with self.subTest(method=method):
                self.assertCallKwDenied(
                    "hpe_emp_a", "hr.employee", method, [[self.employee_a.id]]
                )

    def test_old_and_future_versions_absent(self):
        text = self._pdf_html()
        self.assertLess(self.old_version.date_version, self.today - timedelta(days=1))
        for marker in ("old_job_title", "future_job_title", "manager_email"):
            self.assertNotIn(self.HPE_MARKERS[marker], text)
