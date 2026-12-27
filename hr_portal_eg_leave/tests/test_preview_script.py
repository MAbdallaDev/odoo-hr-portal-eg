import json
import shutil
import subprocess

from lxml import html

from odoo.tests import tagged
from odoo.tools import file_path, mute_logger

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import PAGE

SCRIPT = "hr_portal_eg_leave/static/src/interactions/time_off_preview.js"
RUNNER = "hr_portal_eg_leave/tests/time_off_preview_runner.js"
PREVIEW = f"{PAGE}/preview"
DURATION = ".o_hpe_duration"
EXPIRED = '.o_hpe_msg[data-key="expired"]'
NODES = {
    DURATION: "//div[contains(@class, 'o_hpe_duration')]",
    EXPIRED: "//*[contains(@class, 'o_hpe_msg')][@data-key='expired']",
    ".o_hpe_length": "//*[contains(@class, 'o_hpe_length')]",
    ".o_hpe_balance": "//*[contains(@class, 'o_hpe_balance')]",
    ".o_hpe_balance output": "//*[contains(@class, 'o_hpe_balance')]//output",
    "output": "//output",
    ".o_hpe_support": "//*[contains(@class, 'o_hpe_support')]",
}


def camel_case(name):
    """data-min-hours is dataset.minHours in the browser."""
    first, *rest = name.removeprefix("data-").split("-")
    return first + "".join(part.capitalize() for part in rest)


def dataset(node):
    return {
        camel_case(name): value
        for name, value in node.attrib.items()
        if name.startswith("data-")
    }


def read_form(page):
    """Reduce the form of a rendered page to what the script can see of it."""
    [form] = page.xpath("//form[contains(@class, 'o_hpe_time_off_form')]")
    fields = {}
    for node in form.xpath(".//*[@name]"):
        name = node.get("name")
        if node.tag == "select":
            fields[name] = {
                "options": [
                    {
                        "value": option.get("value"),
                        "selected": "selected" in option.attrib,
                        "dataset": dataset(option),
                    }
                    for option in node.xpath(".//option")
                ]
            }
        elif node.get("type") != "radio" or "checked" in node.attrib:
            fields[name] = {
                "value": node.get("value") or "",
                "required": "required" in node.attrib,
                "min": node.get("min") or "",
            }
    nodes = {
        selector: {"classes": found[0].get("class"), "text": found[0].text_content()}
        for selector, path in NODES.items()
        if (found := form.xpath(f".{path}"))
    }
    return {"dataset": dataset(form), "fields": fields, "nodes": nodes}


@tagged("post_install", "-at_install")
class TestPreviewScript(HpeLeaveHttpCommon):
    """Runs the real script in Node on the form the server renders (FR-007, FR-023).

    Without Node these tests fail on purpose: nothing else proves what the script does.
    """

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _form(self, page="new"):
        response = self.url_open(f"{PAGE}/{page}", allow_redirects=False)
        return read_form(html.fromstring(response.text))

    def _run(self, *steps, form=None, responses=None, **scenario):
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is missing: install it (see make rtlcss).")
        scenario = {
            "form": form or self._form(),
            "steps": steps,
            "csrf_token": "token",
            "responses": responses or [self._duration("2 days")],
            **scenario,
        }
        process = subprocess.run(
            [node, file_path(RUNNER), file_path(SCRIPT)],
            input=json.dumps(scenario),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)

    def _duration(self, display):
        return {"body": json.dumps({"ok": True, "display": display})}

    def _type(self, leave_type, **values):
        return {"set": {"holiday_status_id": str(leave_type.id), **values}}

    def _full_days(self, leave_type=None, end=1):
        return self._type(
            leave_type or self.type_free,
            request_date_from=self._hpe_day(0).isoformat(),
            request_date_to=self._hpe_day(end).isoformat(),
        )

    def _shown(self, seen):
        """The text of the duration after the page opened and after each step."""
        return [state["text"][DURATION] for state in seen["states"]]

    def test_registered_on_the_form(self):
        seen = self._run()
        self.assertEqual(seen["selector"], ".o_hpe_time_off_form")
        self.assertEqual(
            seen["registered"],
            [
                [
                    "public.interactions",
                    "hr_portal_eg_leave.time_off_preview",
                    "HpeTimeOffPreview",
                ]
            ],
        )
        self.assertEqual(
            seen["dynamic_content"],
            {"select, input[type=date], input[type=radio]": ["t-on-change"]},
        )
        self.assertEqual(seen["debounced"], [["refresh", 300]])

    def test_empty_form_asks_nothing(self):
        date = self._hpe_day(0).isoformat()
        seen = self._run(
            self._type(self.type_free), {"set": {"request_date_from": date}}
        )
        self.assertEqual(seen["requests"], [])
        self.assertEqual(self._shown(seen), ["", "", ""])

    def test_refilled_form_is_previewed_when_the_page_opens(self):
        form = self._form()
        values = self._full_days()["set"]
        for option in form["fields"]["holiday_status_id"]["options"]:
            option["selected"] = option["value"] == values["holiday_status_id"]
        for name in ("request_date_from", "request_date_to"):
            form["fields"][name]["value"] = values[name]
        seen = self._run(form=form)
        self.assertEqual(self._shown(seen), ["2 days"])

    def test_blocks_follow_the_type(self):
        seen = self._run(
            self._type(self.type_half, leave_length="half"),
            self._type(self.type_free),
            self._type(self.type_half),
        )
        self.assertEqual(
            [state["visible"][".o_hpe_length"] for state in seen["states"]],
            [False, True, False, True],
        )
        # A length nobody can see any more is set back: the style sheet and the
        # server follow the checked one.
        self.assertEqual(
            [state["values"]["leave_length"] for state in seen["states"]],
            ["full", "half", "full", "full"],
        )

    def test_hidden_dates_do_not_stop_the_form(self):
        full = ["request_date_from", "request_date_to"]
        seen = self._run(
            self._type(self.type_half, leave_length="half"), self._type(self.type_free)
        )
        self.assertEqual(
            [state["disabled"] for state in seen["states"]],
            [["half_day_date"], full, ["half_day_date"]],
        )

    def test_first_days_of_the_calendars(self):
        self.type_half.hpe_past_days = 7
        first, past = (
            self.employee_a._hpe_leave_open_from(leave_type).isoformat()
            for leave_type in (self.type_free, self.type_half)
        )
        form = self._form()
        # Without the script the server refuses what the type does not allow
        self.assertEqual(form["fields"]["request_date_from"]["min"], past)
        start = self._hpe_day(0).isoformat()
        seen = self._run(
            self._type(self.type_half),
            self._type(self.type_free, request_date_from=start),
            {"set": {"request_date_from": "2020-01-01"}},
            form=form,
        )
        self.assertEqual(
            [state["first_days"] for state in seen["states"]],
            [[first] * 3, [past] * 3, [first, start, first], [first] * 3],
        )

    def test_document_required_follows_the_type(self):
        seen = self._run(self._type(self.type_doc), self._type(self.type_free))
        self.assertEqual(
            [state["required"] for state in seen["states"]], [[], ["attachment"], []]
        )
        self.assertEqual(
            [state["visible"][".o_hpe_support"] for state in seen["states"]],
            [False, True, False],
        )

    def test_balance_follows_the_type(self):
        seen = self._run(
            self._type(self.type_paid),
            self._type(self.type_free),
            {"set": {"holiday_status_id": ""}},
        )
        self.assertEqual(
            [
                (
                    state["visible"][".o_hpe_balance"],
                    state["text"][".o_hpe_balance output"],
                )
                for state in seen["states"]
            ],
            [(False, ""), (True, "10 days"), (True, "Not needed"), (False, "")],
        )

    def test_balance_of_the_dates_replaces_the_one_of_today(self):
        """The answer names the balance on the first day; a new choice shows today's."""
        answer = {"ok": True, "display": "2 days", "balance": "5 days"}
        seen = self._run(
            self._full_days(self.type_paid),
            {**self._type(self.type_paid), "wait": False},
            responses=[{"body": json.dumps(answer)}],
        )
        self.assertEqual(
            [state["text"][".o_hpe_balance output"] for state in seen["states"]],
            ["", "5 days", "10 days"],
        )

    def test_request_fields(self):
        half_day = {
            "leave_length": "half",
            "half_day_date": self._hpe_day(2).isoformat(),
            "half_day_period": "pm",
        }
        full = self._full_days()
        full["set"]["name"] = "A private reason"
        seen = self._run(full, self._type(self.type_half, **half_day))
        sent_full, sent_half = seen["requests"]
        full["set"].pop("name")
        self.assertEqual(
            sent_full,
            {
                "url": PREVIEW,
                "options": {
                    "method": "POST",
                    "credentials": "same-origin",
                    "redirect": "manual",
                },
                "fields": {
                    "csrf_token": "token",
                    "leave_length": "full",
                    **full["set"],
                },
            },
        )
        self.assertEqual(
            sent_half["fields"],
            {
                "csrf_token": "token",
                "holiday_status_id": str(self.type_half.id),
                **half_day,
            },
        )

    def test_server_accepts_what_the_script_sends(self):
        half_day = {
            "leave_length": "half",
            "half_day_date": self._hpe_day(2).isoformat(),
            "half_day_period": "am",
        }
        seen = self._run(
            self._full_days(),
            self._type(self.type_half, **half_day),
            csrf_token=self._hpe_csrf(),
        )
        answers = [
            self.url_open(sent["url"], data=sent["fields"], allow_redirects=False)
            for sent in seen["requests"]
        ]
        self.assertEqual([answer.json()["days"] for answer in answers], [2.0, 0.5])
        shown = self._run(self._full_days(), responses=[{"body": answers[0].text}])
        self.assertEqual(self._shown(shown)[-1], answers[0].json()["display"])

    def test_message_written_as_text(self):
        # The stub refuses innerHTML, so the text arrives as it is.
        message = "<img src=x onerror=alert(1)>"
        seen = self._run(
            self._full_days(),
            responses=[{"body": json.dumps({"ok": False, "message": message})}],
        )
        self.assertEqual(self._shown(seen)[-1], message)

    def test_network_failure_writes_nothing(self):
        # No answer at all, then a page of the server or of a proxy.
        for failure in (
            {"network_error": True},
            {"status": 500, "body": "<html>"},
            {"status": 502, "body": ""},
        ):
            with self.subTest(failure=failure):
                seen = self._run(
                    self._full_days(),
                    self._full_days(end=2),
                    responses=[self._duration("2 days"), failure],
                )
                self.assertEqual(self._shown(seen), ["", "2 days", ""])

    def test_expired_session_is_not_a_network_failure(self):
        [sent] = self._run(self._full_days())["requests"]
        with mute_logger("odoo.http"):
            stale_token = self.url_open(
                PREVIEW, data=sent["fields"], allow_redirects=False
            )
        self.assertEqual(stale_token.status_code, 400)
        self.authenticate(None, None)
        no_session = self.url_open(PREVIEW, data=sent["fields"], allow_redirects=False)
        self.assertEqual(no_session.status_code, 303)
        self.assertIn("/web/login", no_session.headers["Location"])

        self._hpe_login("hpe_emp_a")
        for response in (
            {"status": stale_token.status_code, "body": stale_token.text},
            # What a browser gives for a redirect that it must not follow.
            {"type": "opaqueredirect", "status": 0, "body": ""},
        ):
            with self.subTest(status=response["status"]):
                seen = self._run(self._full_days(), responses=[response])
                self.assertEqual(
                    self._shown(seen)[-1],
                    "Your session has expired. Please reload the page and sign in "
                    "again.",
                )

    def test_late_answer_does_not_replace_newer(self):
        responses = [self._duration("2 days"), self._duration("3 days")]
        seen = self._run(
            self._full_days(),
            self._full_days(end=2),
            {"answer": 1},
            {"answer": 0},
            responses=responses,
            hold=True,
        )
        self.assertEqual(self._shown(seen), ["", "", "", "3 days", "3 days"])

    def test_answer_during_the_debounce_is_dropped(self):
        seen = self._run(
            self._full_days(),
            {**self._full_days(end=2), "wait": False},
            {"answer": 0},
            hold=True,
        )
        self.assertEqual(self._shown(seen), ["", "", "", ""])

    def test_authorization_balance_follows_the_month(self):
        """A past month has no number: the one of the day before must not stay."""
        self.type_hours.requires_allocation = True
        self._hpe_quota(self.employee_a, self.type_hours)
        left = "Left this month: 8 hours."
        answers = ("Left in May: 5 hours.", "")
        first = {
            "request_date_from": self._hpe_day(0).isoformat(),
            "request_hour_from": "9.0",
            "request_hour_to": "11.0",
        }
        seen = self._run(
            {"set": first},
            {"set": {"request_date_from": self._hpe_day(1).isoformat()}},
            form=self._form("authorization"),
            responses=[
                {"body": json.dumps({"ok": True, "display": "", "balance": balance})}
                for balance in answers
            ],
        )
        self.assertEqual(
            [state["text"]["output"] for state in seen["states"]], [left, *answers]
        )

    def test_authorization_end_times(self):
        token = self._hpe_csrf()
        seen = self._run(
            {"set": {"request_hour_from": "9.0"}},
            {"set": {"request_hour_to": "12.0"}},
            {"set": {"request_date_from": self._hpe_day(0).isoformat()}},
            {"set": {"request_hour_from": "8.0"}},
            form=self._form("authorization"),
            responses=[self._duration("3 hours")],
            csrf_token=token,
        )
        self.assertEqual(
            [
                (state["end_times"][0], state["end_times"][-1])
                for state in seen["states"]
            ],
            [("8.0", "17.0")] + [("10.0", "12.0")] * 3 + [("9.0", "11.0")],
        )
        self.assertEqual(seen["states"][3]["values"]["request_hour_to"], "12.0")
        self.assertEqual(self._shown(seen)[3:], ["3 hours", ""])
        # The chosen end is no longer possible: the employee chooses again.
        self.assertEqual(seen["states"][4]["values"]["request_hour_to"], "")
        [sent] = seen["requests"]
        self.assertEqual(
            sent["fields"],
            {
                "csrf_token": token,
                "form": "authorization",
                "request_date_from": self._hpe_day(0).isoformat(),
                "request_hour_from": "9.0",
                "request_hour_to": "12.0",
            },
        )
        answer = self.url_open(sent["url"], data=sent["fields"], allow_redirects=False)
        self.assertEqual(answer.json()["display"], "3 hours")
