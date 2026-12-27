import json
import shutil
import subprocess
import time

from odoo.tests import tagged
from odoo.tools import file_path

from .common import CAIRO, HpeAttendanceHttpCommon
from .test_attendance_controller import CHECK, HpeAttendancePageMixin

SCRIPT = "hr_portal_eg_attendance/static/src/interactions/attendance_punch.js"
RUNNER = "hr_portal_eg_attendance/tests/attendance_punch_runner.js"


@tagged("post_install", "-at_install")
class TestPunchScript(HpeAttendancePageMixin, HpeAttendanceHttpCommon):
    """Runs the real script in Node with a stubbed browser (FR-007, US2.9).

    Node is needed anyway for rtlcss. Without it these tests fail on purpose:
    nothing else proves what the button does.
    """

    def _punch(self, action="check_in", response='{"ok": true}', **scenario):
        """One press of the button; answers what the script did."""
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is missing: install it (see make rtlcss).")
        scenario = {
            "action": action,
            "csrf_token": "token",
            "position": {
                "coords": {
                    "latitude": CAIRO[0],
                    "longitude": CAIRO[1],
                    "accuracy": 12.5,
                },
                "timestamp": time.time() * 1000,
            },
            "response": response,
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

    def _assert_refused_in_browser(self, seen, key):
        """The message of the cause is shown and nothing reaches the server."""
        self.assertEqual(seen["requests"], [])
        self.assertEqual(seen["reloads"], 0)
        last = seen["results"][-1]
        self.assertEqual(last["text"], f"<{key}>")
        self.assertIn("alert-danger", last["classes"])
        self.assertNotIn("d-none", last["classes"])

    def test_registered_on_the_page_section(self):
        seen = self._punch()
        self.assertEqual(seen["selector"], ".o_hpe_attendance")
        self.assertEqual(
            seen["registered"],
            [
                [
                    "public.interactions",
                    "hr_portal_eg_attendance.punch",
                    "HpeAttendancePunch",
                ]
            ],
        )
        # Odoo's lock ignores a second press while the first one is running.
        self.assertEqual(seen["locked"], [["onPunch", True]])

    def test_position_read_only_on_press(self):
        seen = self._punch()
        # Not while the page opens, and the press is the only event listened to.
        self.assertEqual(seen["before_click"], 0)
        self.assertEqual(seen["dynamic_content"], {".o_hpe_punch": ["t-on-click"]})
        self.assertEqual(
            seen["geolocation"],
            [{"enableHighAccuracy": True, "timeout": 15000, "maximumAge": 0}],
        )

    def test_request_fields(self):
        seen = self._punch(
            "check_out",
            position={
                "coords": {"latitude": 30.5, "longitude": -31.25, "accuracy": 7},
                "timestamp": 1700000000123.6,
            },
        )
        self.assertEqual(
            seen["requests"],
            [
                {
                    "url": CHECK,
                    "options": {"method": "POST", "credentials": "same-origin"},
                    "fields": {
                        "csrf_token": "token",
                        "action": "check_out",
                        "latitude": "30.5",
                        "longitude": "-31.25",
                        "accuracy": "7",
                        "position_ts": "1700000000124",
                    },
                }
            ],
        )

    def test_server_accepts_what_the_script_sends(self):
        self._hpe_login("hpe_emp_a")
        for action, code in (("check_in", "checked_in"), ("check_out", "checked_out")):
            with self.subTest(action=action):
                seen = self._punch(action, csrf_token=self._hpe_csrf())
                [sent] = seen["requests"]
                answer = self.url_open(
                    sent["url"], data=sent["fields"], allow_redirects=False
                )
                self.assertEqual(answer.json()["code"], code)
        attendance = self._attendances(self.employee_a)
        self.assertEqual(len(attendance), 1)
        self.assertTrue(attendance.check_out)

    def test_browser_refusal_sends_nothing(self):
        for code, key in (
            (1, "denied"),
            (2, "unavailable"),
            (3, "timeout"),
            (None, "unavailable"),
        ):
            with self.subTest(code=code):
                seen = self._punch(position_error=code)
                self._assert_refused_in_browser(seen, key)

    def test_no_position_read_without_https_or_support(self):
        for scenario, key in (
            ({"insecure": True}, "insecure"),
            ({"unsupported": True}, "unsupported"),
        ):
            with self.subTest(key=key):
                seen = self._punch(**scenario)
                self._assert_refused_in_browser(seen, key)
                self.assertEqual(seen["geolocation"], [])

    def test_success_shows_message_and_reloads(self):
        seen = self._punch(response='{"ok": true, "message": "You are in."}')
        self.assertEqual(
            [result["text"] for result in seen["results"]],
            ["<sending>", "You are in."],
        )
        self.assertIn("alert-success", seen["results"][-1]["classes"])
        self.assertEqual(seen["reloads"], 1)

    def test_server_refusal_shown_without_reload(self):
        seen = self._punch(response='{"ok": false, "message": "Too far."}')
        self.assertEqual(seen["results"][-1]["text"], "Too far.")
        self.assertIn("alert-danger", seen["results"][-1]["classes"])
        self.assertEqual(seen["reloads"], 0)

    def test_network_failure_shown(self):
        # No answer at all, then an answer that is not JSON.
        for scenario in ({"network_error": True}, {"response": "<html>"}):
            with self.subTest(scenario=scenario):
                seen = self._punch(**scenario)
                self.assertEqual(seen["results"][-1]["text"], "<network>")
                self.assertIn("alert-danger", seen["results"][-1]["classes"])
                self.assertEqual(seen["reloads"], 0)

    def test_confirmed_check_out(self):
        seen = self._punch("check_out", answer="check_out")
        self.assertEqual(seen["dialogs"], 1)
        # The location is read after the answer, never before it (FR-040)
        self.assertEqual(seen["position_before_answer"], 0)
        [sent] = seen["requests"]
        self.assertEqual(sent["fields"]["action"], "check_out")
        self.assertEqual(seen["reloads"], 1)

    def test_cancel_and_escape_send_nothing(self):
        # The runner starts with the answer of an earlier press still in the dialog
        for answer in ("cancel", "escape"):
            with self.subTest(answer=answer):
                seen = self._punch("check_out", answer=answer)
                self.assertEqual(seen["dialogs"], 1)
                self.assertEqual(seen["geolocation"], [])
                self.assertEqual(seen["requests"], [])
                self.assertEqual(seen["results"], [])
                self.assertEqual(seen["reloads"], 0)
                self.assertEqual(seen["focused"], 1)

    def test_no_question_without_dialog(self):
        seen = self._punch("check_out")
        self.assertEqual(seen["dialogs"], 0)
        self.assertEqual(len(seen["requests"]), 1)

    def test_no_question_for_check_in(self):
        seen = self._punch("check_in", answer="cancel")
        self.assertEqual(seen["dialogs"], 0)
        self.assertEqual(len(seen["requests"]), 1)
