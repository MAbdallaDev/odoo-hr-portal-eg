import re
from unittest.mock import patch

from lxml import html
from psycopg2.errors import SerializationFailure

from odoo.exceptions import ValidationError
from odoo.modules import Manifest
from odoo.tests import TransactionCase, tagged
from odoo.tools import file_open, mute_logger

from .common import HpeLeaveHttpCommon

PAGE = "/my/ess/time-off"


class RealFailure(SerializationFailure):
    pgcode = "40001"  # PostgreSQL sets it; Odoo reads it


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

    def test_list_shows_balance_and_status(self):
        self._own_leave()
        self._hpe_login("hpe_emp_a")
        text = self._tree().text_content()
        for expected in ("HPE Paid", "10 days", "HPE Free", "Pending"):
            self.assertIn(expected, text)

    def test_pending_days_on_the_page_and_the_form(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        self._hpe_login("hpe_emp_a")
        [card] = self._tree().xpath("//div[hasclass('o_hpe_balances')]/div")
        self.assertEqual(
            card.text_content().split(),
            "HPE Paid 10 days 2 days pending approval".split(),
        )
        tree = self._tree(f"{PAGE}/new")
        [option] = tree.xpath(f"//option[@value='{self.type_paid.id}']")
        self.assertEqual(option.get("data-balance"), "8 days")
        self.assertIn("Available to request", tree.text_content())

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
        # The way a person gets there: the link of the pager
        links = self._tree(PAGE).xpath("//ul[contains(@class, 'pagination')]//a/@href")
        [link] = {link for link in links if link.endswith("2")}
        tree = self._tree(link)
        self.assertEqual(
            len(tree.xpath("//table[@id='hpe_time_off_table']/tbody/tr")), 5
        )

    def test_notice_code_rendered(self):
        self._hpe_login("hpe_emp_a")
        cases = {
            "time_off_submitted": ("success", "Your time off request was submitted."),
            "time_off_withdrawn": ("success", "Your time off request was withdrawn."),
            "time_off_cancelled": ("success", "Your time off request was cancelled."),
            "authorization_submitted": (
                "success",
                "Your authorization request was submitted.",
            ),
            "authorization_withdrawn": (
                "success",
                "Your authorization request was withdrawn.",
            ),
            "authorization_cancelled": (
                "success",
                "Your authorization request was cancelled.",
            ),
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


class HpeTimeOffFormMixin(HpeTimeOffPageMixin):
    NEW = URL = f"{PAGE}/new"
    PDF = b"%PDF-1.4\n%test\n"

    def _days(self, leave_type=None, start=0, end=1, **extra):
        return self._hpe_values(
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **extra,
        )

    def _submit(self, values, files=None):
        return self._hpe_post(self.URL, values, files)

    def _assert_refused(self, message, values, files=None):
        """The form comes back with the message, and nothing was created."""
        before = self._leaves()
        response = self._submit(values, files)
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.text)
        alerts = tree.xpath("//div[contains(@class, 'alert-danger')]")
        self.assertEqual([a.text_content().strip() for a in alerts], [message])
        self.assertEqual(self._leaves(), before)
        return tree


@tagged("post_install", "-at_install")
class TestTimeOffTemplates(HpeTimeOffFormMixin, HpeLeaveHttpCommon):
    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _detail(self, leave):
        return self._tree(f"{PAGE}/{leave.id}")

    def _actions(self, leave):
        """Return the actions the detail page offers for a request."""
        path = f"{PAGE}/{leave.id}/"
        actions = self._detail(leave).xpath("//section//form/@action")
        self.assertTrue(all(action.startswith(path) for action in actions), actions)
        return [action.removeprefix(path) for action in actions]

    def test_form_lists_only_offered_types(self):
        names = [
            option.text_content().strip()
            for option in self._tree(self.NEW).xpath("//select/option[@value!='']")
        ]
        for leave_type in (self.type_paid, self.type_half, self.type_doc):
            self.assertIn(leave_type.name, names)
        for leave_type in (
            self.type_hidden,
            self.type_other_company,
            self.type_noalloc,
            self.type_hours,
        ):
            self.assertNotIn(leave_type.name, names)

    def test_form_has_csrf_and_enctype(self):
        [form] = self._tree(self.NEW).xpath("//section//form")
        self.assertEqual(form.get("enctype"), "multipart/form-data")
        self.assertEqual((form.get("method"), form.get("action")), ("post", self.NEW))
        self.assertTrue(form.xpath(".//input[@name='csrf_token']/@value")[0])

    def test_form_has_length_choice_and_document(self):
        self.company_a.hpe_max_upload_mb = 3
        [form] = self._tree(self.NEW).xpath("//section//form")
        radios = form.xpath(".//input[@name='leave_length']")
        self.assertEqual([r.get("value") for r in radios], ["full", "half"])
        self.assertEqual([bool(r.get("checked")) for r in radios], [True, False])
        self.assertEqual(len(form.xpath(".//input[@type='file']")), 1)
        self.assertIn(
            "PDF, JPEG, PNG or WEBP, up to 3 MB.",
            " ".join(form.text_content().split()),
        )

    def test_balance_not_in_type_label(self):
        [option] = self._tree(self.NEW).xpath(f"//option[@value='{self.type_paid.id}']")
        self.assertEqual(option.text_content().strip(), "HPE Paid")
        self.assertEqual(option.get("data-balance"), "10 days")
        self.assertEqual(option.get("data-unit"), "day")
        [option] = self._tree(self.NEW).xpath(f"//option[@value='{self.type_doc.id}']")
        # No balance: the script hides the field
        self.assertFalse(option.get("data-balance"))
        self.assertEqual(option.get("data-support"), "1")

    def test_form_has_no_employee_or_state_field(self):
        names = set(self._tree(self.NEW).xpath("//section//form//*[@name]/@name"))
        self.assertEqual(
            names,
            {
                "csrf_token",
                "holiday_status_id",
                "leave_length",
                "request_date_from",
                "request_date_to",
                "half_day_date",
                "half_day_period",
                "name",
                "attachment",
            },
        )

    def test_detail_shows_fields(self):
        leave = self._own_leave(end=1, private_name="Family <b>visit</b>")
        tree = self._detail(leave)
        info = {
            dt.text_content().strip(): " ".join(dt.getnext().text_content().split())
            for dt in tree.xpath("//dl[contains(@class, 'o_hpe_info')]/dt")
        }
        values = self.employee_a.with_user(
            self.employee_a.user_id
        )._hpe_leave_detail_values(leave.id)
        self.assertEqual(
            info,
            {
                "Type": "HPE Free",
                "From": values["date_from"],
                "To": values["date_to"],
                "Duration": "2 days",
                "Status": "Pending To Approve",
                "Reason": "Family <b>visit</b>",
                "Requested on": values["created"],
            },
        )

    def test_detail_buttons_for_confirm_future(self):
        self.assertEqual(self._actions(self._own_leave()), ["withdraw"])

    def test_detail_buttons_for_validate_future(self):
        self.assertEqual(self._actions(self._own_leave(state="validate")), ["cancel"])

    def test_detail_no_buttons_for_past_or_refused(self):
        past = self._hpe_day(0, weeks=-1)
        for leave in (
            self._own_leave(state="refuse"),
            self._hpe_make_leave(
                self.employee_a, self.type_free, past, past, state="validate"
            ),
        ):
            with self.subTest(state=leave.state):
                self.assertEqual(self._actions(leave), [])

    def test_templates_use_logical_classes(self):
        for url in (
            self.NEW,
            f"{PAGE}/authorization",
            f"{PAGE}/{self._own_leave().id}",
        ):
            [section] = self._tree(url).xpath(
                "//section[contains(@class, 'o_hpe_time_off')]"
            )
            classes = " ".join(section.xpath(".//@class"))
            self.assertNotRegex(classes, r"\b(text|float)-(left|right)\b|\b[mp][lr]-")


@tagged("post_install", "-at_install")
class TestTimeOffRoutes(HpeTimeOffFormMixin, HpeLeaveHttpCommon):
    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def test_new_page_200(self):
        self.assertIn("Request time off", self._get(self.NEW))

    def test_post_new_success_redirects_to_detail(self):
        response = self._submit(self._days())
        leave = self._leaves()
        self.assertEqual(len(leave), 1)
        self.assertEqual(response.status_code, 303)
        path = f"{PAGE}/{leave.id}?hpe_notice=time_off_submitted"
        self.assertTrue(response.headers["Location"].endswith(path))
        self.assertEqual(
            self._notices(self._tree(path)),
            [("alert-success", "Your time off request was submitted.")],
        )

    def test_post_new_creates_leave_for_session_employee(self):
        self._submit(self._days(name="Trip"), {"attachment": ("note.pdf", self.PDF)})
        [leave] = self._leaves()
        self.assertEqual(leave.state, "confirm")
        self.assertEqual(leave.holiday_status_id, self.type_free)
        self.assertEqual(leave.request_date_from, self._hpe_day(0))
        self.assertEqual(leave.request_date_to, self._hpe_day(1))
        self.assertEqual(leave.private_name, "Trip")
        self.assertEqual(leave.attachment_ids.mapped("name"), ["note.pdf"])

    def test_post_ignores_extra_parameters(self):
        self._submit(
            self._days(
                employee_id=self.employee_b.id,
                state="validate",
                company_id=self.company_b.id,
                user_id=self.employee_b.user_id.id,
                date_from="2020-01-01 08:00:00",
            )
        )
        [leave] = self._leaves()
        self.assertEqual(leave.state, "confirm")
        self.assertEqual(leave.company_id, self.company_a)
        self.assertEqual(leave.request_date_from, self._hpe_day(0))
        self.assertFalse(self._leaves(self.employee_b))

    def test_post_overlap_shows_fixed_message_and_refills_form(self):
        self._own_leave()
        values = self._days(name='A "quoted" <b>reason</b>')
        tree = self._assert_refused(
            self._hpe_overlap_text(0, 0, self.type_free), values
        )
        for name in ("request_date_from", "request_date_to"):
            self.assertEqual(
                tree.xpath(f"//input[@name='{name}']/@value"), [values[name]]
            )
        self.assertEqual(
            tree.xpath("//option[@selected]/@value"), [str(self.type_free.id)]
        )
        [reason] = tree.xpath("//textarea[@name='name']")
        self.assertEqual(reason.text_content().strip(), values["name"])

    def test_refused_half_day_refills_form(self):
        self._own_leave()
        tree = self._assert_refused(
            self._hpe_overlap_text(0, 0, self.type_free),
            {
                "holiday_status_id": str(self.type_half.id),
                "leave_length": "half",
                "half_day_date": self._hpe_day(0).isoformat(),
                "half_day_period": "pm",
            },
        )
        self.assertEqual(
            tree.xpath("//input[@type='radio'][@checked]/@value"), ["half", "pm"]
        )

    def test_post_balance_message(self):
        self._assert_refused(
            "You do not have enough balance for this time off type.",
            self._days(self.type_paid, end=14),
        )

    def test_pending_days_cannot_be_asked_for_twice(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        # Ten days are left until the approval, but two of them are asked for
        self._assert_refused(
            "You do not have enough balance for this time off type.",
            self._days(self.type_paid, start=7, end=18),
        )

    def test_post_mandatory_day_message(self):
        self.env["hr.leave.mandatory.day"].create(
            {
                "name": "Stock count",
                "start_date": self._hpe_day(1),
                "end_date": self._hpe_day(1),
                "company_id": self.company_a.id,
            }
        )
        self._assert_refused(
            "These dates include a mandatory working day.", self._days()
        )

    def test_post_hidden_type_message(self):
        self._assert_refused(
            "This time off type is not available.", self._days(self.type_hidden)
        )

    def test_post_end_before_start_message(self):
        self._assert_refused(
            "The end date must be on or after the start date.",
            self._days(start=2, end=1),
        )

    def test_post_missing_document_message(self):
        message = "Please attach a supporting document for this time off type."
        self._assert_refused(message, self._days(self.type_doc))
        # What a browser sends when no file was chosen
        self._assert_refused(
            message, self._days(self.type_doc), {"attachment": ("", b"")}
        )

    def test_post_upload_too_big_message(self):
        self.company_a.hpe_max_upload_mb = 1
        self._assert_refused(
            "The file is too large. The maximum size is 1 MB.",
            self._days(),
            {"attachment": ("big.pdf", self.PDF + b"0" * 1024 * 1024)},
        )

    def test_post_file_in_place_of_text(self):
        values = self._days()
        del values["request_date_from"]
        tree = self._assert_refused(
            "Please enter a valid date.",
            values,
            {"request_date_from": ("a.pdf", self.PDF)},
        )
        self.assertFalse(tree.xpath("//input[@name='request_date_from']/@value"))

    def test_post_without_csrf_is_400(self):
        with self.assertLogs("odoo.http", "WARNING"):
            response = self.url_open(self.NEW, data=self._days())
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self._leaves())

    def test_post_native_error_shows_fixed_text(self):
        with patch.object(
            self.registry["hr.leave"],
            "create",
            side_effect=ValidationError("Mona Adel secret"),
        ):
            tree = self._assert_refused(
                "Your time off request could not be submitted. "
                "Please check the dates and try again.",
                self._days(),
            )
        self.assertNotIn("secret", tree.text_content())

    def test_post_unexpected_exception_shows_generic_text(self):
        with (
            patch.object(
                self.registry["hr.leave"], "create", side_effect=RuntimeError("boom")
            ),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "ERROR") as logs,
        ):
            tree = self._assert_refused(
                "Something went wrong. Please try again or contact HR.", self._days()
            )
        self.assertEqual(len(logs.output), 1)
        self.assertNotIn("boom", tree.text_content())

    def test_detail_own_200(self):
        self.assertIn("HPE Free", self._get(f"{PAGE}/{self._own_leave().id}"))

    def test_detail_foreign_404_same_as_unknown(self):
        day = self._hpe_day(0)
        foreign = self._hpe_make_leave(self.employee_b, self.type_free, day, day)
        bodies = set()
        for leave_id in (foreign.id, 999999999, 10**30):
            body = self._get(f"{PAGE}/{leave_id}", status=404)
            bodies.add(re.sub(r'csrf_token: "[^"]*"', "", body))
        self.assertEqual(len(bodies), 1)

    def test_get_new_has_no_side_effect(self):
        self._get(f"{self.NEW}?holiday_status_id={self.type_free.id}")
        self.assertFalse(self._leaves())

    def _preview(self, values):
        response = self._hpe_post(f"{PAGE}/preview", values)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_serialization_failure_is_retried(self):
        """Odoo runs a submit again, with its file, and one request stays."""
        native = self.env.registry["hr.employee"]._hpe_leave_create
        calls = []

        def create(employee, values, upload=None):
            leave_id = native(employee, values, upload=upload)
            calls.append(leave_id)
            if len(calls) == 1:
                raise RealFailure()
            return leave_id

        with (
            patch.object(self.env.registry["hr.employee"], "_hpe_leave_create", create),
            mute_logger("odoo.http", "odoo.service.model"),
        ):
            response = self._submit(self._days(), {"attachment": ("a.pdf", self.PDF)})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(len(calls), 2)
        [leave] = self._leaves()
        self.assertEqual(leave.id, calls[1])
        self.assertEqual(leave.attachment_ids.raw, self.PDF)

    def test_preview_ok_json(self):
        self.assertEqual(
            self._preview(self._days()),
            {"ok": True, "display": "2 days", "days": 2.0, "hours": 16.0},
        )
        self.assertFalse(self._leaves())

    def test_preview_message_json(self):
        self.assertEqual(
            self._preview(self._days(start=2, end=1)),
            {
                "ok": False,
                "message": "The end date must be on or after the start date.",
            },
        )

    def test_preview_without_csrf_is_400(self):
        with self.assertLogs("odoo.http", "WARNING"):
            response = self.url_open(f"{PAGE}/preview", data=self._days())
        self.assertEqual(response.status_code, 400)

    def test_preview_declared_before_int_route(self):
        response = self._hpe_post(f"{PAGE}/preview")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"ok": False, "message": "This time off type is not available."},
        )

    def test_preview_not_an_employee(self):
        self._hpe_login("hpe_customer")
        response = self._hpe_post(f"{PAGE}/preview", self._days())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json(),
            {
                "ok": False,
                "message": "Your account does not have access to Employee "
                "Self-Service. Please contact HR.",
            },
        )


@tagged("post_install", "-at_install", "hpe_security")
class TestAuthorizationRoutes(HpeTimeOffFormMixin, HpeLeaveHttpCommon):
    """The authorization form (FR-022, FR-023); its rules: test_authorization.py."""

    URL = f"{PAGE}/authorization"

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _hours(self, start="9.0", end="11.0", **extra):
        return {
            "request_date_from": self._hpe_day(0).isoformat(),
            "request_hour_from": start,
            "request_hour_to": end,
            **extra,
        }

    def _assert_no_authorization(self, response):
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["Location"].endswith(PAGE))
        self.assertFalse(self._leaves())

    def test_button_only_with_type(self):
        self.assertIn(f'href="{self.URL}"', self._get())
        self.type_hours.hpe_portal_available = False
        self.assertNotIn("Request authorization", self._get())
        self.type_hours.hpe_portal_available = True
        self.company_a.hpe_authorization_type_id = False
        self.assertNotIn("Request authorization", self._get())

    def test_form_200(self):
        self.company_a.hpe_authorization_max_hours = 2.5
        tree = self._tree(self.URL)
        [form] = tree.xpath("//form[contains(@class, 'o_hpe_time_off_form')]")
        self.assertEqual((form.get("method"), form.get("action")), ("post", self.URL))
        self.assertEqual(
            form.xpath(".//*[@name]/@name"),
            [
                "csrf_token",
                "form",
                "request_date_from",
                "request_hour_from",
                "request_hour_to",
                "name",
            ],
        )
        self.assertEqual(form.xpath(".//input[@name='form']/@value"), ["authorization"])
        self.assertEqual(
            (form.get("data-min-hours"), form.get("data-max-hours")), ("1.0", "2.5")
        )
        for name in ("request_hour_from", "request_hour_to"):
            times = form.xpath(f".//select[@name='{name}']/option/@value")
            self.assertEqual((times[0], times[1], times[-1]), ("", "8.0", "17.0"))
            self.assertEqual(len(times), 20)
        text = " ".join(form.text_content().split())
        self.assertIn(
            "Working hours: 08:00 to 17:00. For another time, please contact HR.", text
        )
        self.assertIn("From 1 hour to 2:30 hours.", text)
        self.assertNotIn("Available balance", text)

    def test_form_shows_the_balance_of_an_allocation(self):
        self.type_hours.requires_allocation = True
        self._hpe_allocate(self.employee_a, self.type_hours, 1)
        [balance] = self._tree(self.URL).xpath("//form//output")
        self.assertEqual(balance.text_content().strip(), "Left: 8 hours.")

    def test_form_without_type_redirects(self):
        self.company_a.hpe_authorization_type_id = False
        self._assert_no_authorization(self.url_open(self.URL, allow_redirects=False))

    def test_post_success_redirects_to_detail(self):
        response = self._submit(self._hours(name="Bank"))
        [leave] = self._leaves()
        self.assertEqual(
            (leave.holiday_status_id, leave.state, leave.private_name),
            (self.type_hours, "confirm", "Bank"),
        )
        self.assertEqual(response.status_code, 303)
        path = f"{PAGE}/{leave.id}?hpe_notice=authorization_submitted"
        self.assertTrue(response.headers["Location"].endswith(path))
        text = " ".join(self._tree(path).text_content().split())
        for expected in (
            "Your authorization request was submitted.",
            "Date",
            "09:00 to 11:00",
            "2 hours",
        ):
            self.assertIn(expected, text)

    def test_post_without_type_creates_nothing(self):
        self.company_a.hpe_authorization_type_id = False
        self._assert_no_authorization(self._submit(self._hours()))

    def test_post_invalid_refills_form(self):
        values = self._hours("9.0", "15.0", name='A "quoted" <b>reason</b>')
        tree = self._assert_refused(
            "An authorization must be from 1 hour to 3 hours.", values
        )
        self.assertEqual(
            tree.xpath("//input[@name='request_date_from']/@value"),
            [values["request_date_from"]],
        )
        self.assertEqual(tree.xpath("//option[@selected]/@value"), ["9.0", "15.0"])
        [reason] = tree.xpath("//textarea[@name='name']")
        self.assertEqual(reason.text_content().strip(), values["name"])

    def test_post_extra_parameters_ignored(self):
        self._submit(
            self._hours(
                holiday_status_id=self.type_free.id,
                employee_id=self.employee_b.id,
                request_date_to=self._hpe_day(3).isoformat(),
                state="validate",
                company_id=self.company_b.id,
                user_id=self.employee_b.user_id.id,
            ),
            {"attachment": ("note.pdf", self.PDF)},
        )
        [leave] = self._leaves()
        self.assertEqual(leave.holiday_status_id, self.type_hours)
        self.assertEqual((leave.state, leave.company_id), ("confirm", self.company_a))
        self.assertEqual(leave.request_date_to, self._hpe_day(0))
        self.assertFalse(leave.attachment_ids)
        self.assertFalse(self._leaves(self.employee_b))

    def test_post_unexpected_exception_shows_generic_text(self):
        with (
            patch.object(
                self.registry["hr.leave"], "create", side_effect=RuntimeError("boom")
            ),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "ERROR"),
        ):
            tree = self._assert_refused(
                "Something went wrong. Please try again or contact HR.", self._hours()
            )
        self.assertNotIn("boom", tree.text_content())

    def test_post_without_csrf_is_400(self):
        with self.assertLogs("odoo.http", "WARNING"):
            response = self.url_open(self.URL, data=self._hours())
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self._leaves())

    def _preview(self, values):
        return self._hpe_post(f"{PAGE}/preview", values).json()

    def test_preview_authorization(self):
        self.assertEqual(
            self._preview(self._hours(form="authorization")),
            {"ok": True, "display": "2 hours", "days": 0.25, "hours": 2.0},
        )
        self.assertEqual(
            self._preview(self._hours("9.0", "9.5", form="authorization")),
            {
                "ok": False,
                "message": "An authorization must be from 1 hour to 3 hours.",
            },
        )
        # Any other value is the time off form, which needs a type.
        for form in ({}, {"form": "other"}):
            self.assertEqual(
                self._preview(self._hours(**form)),
                {"ok": False, "message": "This time off type is not available."},
            )
        self.assertFalse(self._leaves())


@tagged("post_install", "-at_install", "hpe_security")
class TestWithdrawCancelRoutes(HpeTimeOffPageMixin, HpeLeaveHttpCommon):
    LOCKED = "This request can no longer be changed from the portal. Please contact HR."

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _assert_change(self, leave, action, notice, back=None, data=None):
        """Post the action; check the redirect and the text of the notice."""
        response = self._hpe_post(f"{PAGE}/{leave.id}/{action}", data)
        self.assertEqual(response.status_code, 303)
        back = f"/{leave.id}" if back is None else back
        code, tone, text = notice
        path = f"{PAGE}{back}?hpe_notice={code}"
        self.assertTrue(response.headers["Location"].endswith(path))
        self.assertEqual(self._notices(self._tree(path)), [(tone, text)])

    def _assert_locked(self, leave, action):
        state = leave.state
        notice = ("time_off_locked", "alert-warning", self.LOCKED)
        self._assert_change(leave, action, notice)
        self.assertEqual(leave.exists().state, state)

    def _assert_cancelled(self, leave, data=None):
        text = "Your time off request was cancelled."
        notice = ("time_off_cancelled", "alert-success", text)
        self._assert_change(leave, "cancel", notice, data=data)
        self.assertEqual(leave.state, "cancel")

    def test_withdraw_success_redirect(self):
        leave = self._own_leave()
        text = "Your time off request was withdrawn."
        notice = ("time_off_withdrawn", "alert-success", text)
        self._assert_change(leave, "withdraw", notice, back="")
        self.assertEqual(leave.state, "cancel")
        # A second click gets the same answer
        self._assert_change(leave, "withdraw", notice, back="")

    def test_cancel_success_redirect(self):
        self._assert_cancelled(self._own_leave(state="validate"))

    def test_cancel_with_reason_note(self):
        leave = self._own_leave(state="validate")
        self._assert_cancelled(leave, {"reason": "  The trip\r\nwas <b>moved</b> "})
        body = " ".join(leave.message_ids.mapped("body"))
        self.assertIn("<p>The trip\nwas &lt;b&gt;moved&lt;/b&gt;</p>", body)

    def test_foreign_404_and_unchanged(self):
        """Foreign and unknown ids get the same answer, whatever is posted."""
        monday = self._hpe_day(0)
        for action, state in (("withdraw", "confirm"), ("cancel", "validate")):
            with self.subTest(action=action):
                leave = self._hpe_make_leave(
                    self.employee_b, self.type_free, monday, monday, state=state
                )
                self.assertHpeNotFound(f"{PAGE}/{leave.id}/{action}", "POST")
                self.assertHpeNotFound(f"{PAGE}/999999999/{action}", "POST")
                self.assertEqual(leave.exists().state, state)
                leave._force_cancel()

    def test_withdraw_approved_locked_notice(self):
        self._assert_locked(self._own_leave(state="validate"), "withdraw")

    def test_cancel_pending_locked_notice(self):
        self._assert_locked(self._own_leave(), "cancel")

    def test_cancel_started_locked_notice(self):
        leave = self._own_leave(state="validate")
        with patch.object(
            self.env.registry["hr.employee"],
            "_hpe_today",
            lambda employee: self._hpe_day(1),
        ):
            self._assert_locked(leave, "cancel")

    def test_reason_too_long_notice(self):
        leave = self._own_leave(state="validate")
        text = "The reason is too long. The maximum is 500 characters."
        notice = ("time_off_reason_too_long", "alert-warning", text)
        self._assert_change(leave, "cancel", notice, data={"reason": "x" * 501})
        self.assertEqual(leave.state, "validate")
        # A browser sends every line break as two characters
        self._assert_cancelled(leave, {"reason": "x\r\n" * 249 + "xx"})

    def test_file_in_place_of_reason(self):
        leave = self._own_leave(state="validate")
        response = self._hpe_post(
            f"{PAGE}/{leave.id}/cancel", files={"reason": ("a.txt", b"text")}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(leave.state, "cancel")

    def test_get_is_405(self):
        leave = self._own_leave()
        for action in ("withdraw", "cancel"):
            self._get(f"{PAGE}/{leave.id}/{action}", 405)
        self.assertEqual(leave.exists().state, "confirm")

    def test_without_csrf_is_400(self):
        pending = self._own_leave()
        approved = self._own_leave(start=1, state="validate")
        for leave, action in ((pending, "withdraw"), (approved, "cancel")):
            state = leave.state
            with mute_logger("odoo.http"):
                response = self.url_open(f"{PAGE}/{leave.id}/{action}", data={"a": "b"})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(leave.exists().state, state)

    def test_extra_parameters_ignored(self):
        foreign = self._hpe_make_leave(
            self.employee_b,
            self.type_free,
            self._hpe_day(0),
            self._hpe_day(0),
            state="validate",
        )
        leave = self._own_leave(state="validate")
        extra = {
            "employee_id": self.employee_b.id,
            "state": "refuse",
            "leave_ids": foreign.id,
        }
        self._assert_cancelled(leave, extra)
        self.assertEqual(leave.employee_id, self.employee_a)
        self.assertEqual(foreign.state, "validate")

    def test_unexpected_exception_shows_fixed_text(self):
        def fail(employee, leave_id, reason=None):
            raise ValueError("secret detail")

        leave = self._own_leave(state="validate")
        with (
            patch.object(self.env.registry["hr.employee"], "_hpe_leave_cancel", fail),
            self.assertLogs("odoo.addons.hr_portal_eg_leave", "ERROR"),
        ):
            self._assert_locked(leave, "cancel")

    def test_serialization_failure_is_retried(self):
        """Odoo runs the request again: the page never answers with an old state."""
        native = self.env.registry["hr.employee"]._hpe_leave_cancel
        calls = []

        def cancel(employee, leave_id, reason=None):
            calls.append(leave_id)
            if len(calls) == 1:
                raise RealFailure()
            return native(employee, leave_id, reason)

        leave = self._own_leave(state="validate")
        with (
            patch.object(self.env.registry["hr.employee"], "_hpe_leave_cancel", cancel),
            mute_logger("odoo.http", "odoo.service.model"),
        ):
            self._assert_cancelled(leave)
        self.assertEqual(calls, [leave.id, leave.id])


@tagged("post_install", "-at_install")
class TestPreviewAssets(TransactionCase):
    def test_js_has_no_forbidden_calls(self):
        with file_open(
            "hr_portal_eg_leave/static/src/interactions/time_off_preview.js"
        ) as script:
            source = script.read()
        self.assertIn("HpeTimeOffPreview", source)
        for forbidden in ("innerHTML", "console.log", "publicWidget", "_t("):
            self.assertNotIn(forbidden, source)

    def test_js_registered_in_manifest_assets(self):
        assets = Manifest.for_addon("hr_portal_eg_leave")["assets"]
        self.assertIn(
            "hr_portal_eg_leave/static/src/interactions/**/*",
            assets["web.assets_frontend"],
        )

    def test_script_is_in_the_bundle(self):
        paths = [
            path
            for path, *_rest in self.env["ir.asset"]._get_asset_paths(
                "web.assets_frontend", {}
            )
        ]
        self.assertIn(
            "/hr_portal_eg_leave/static/src/interactions/time_off_preview.js", paths
        )
