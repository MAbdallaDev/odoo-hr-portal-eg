import json
import shutil
import subprocess

from odoo.tests import TransactionCase, tagged
from odoo.tools import file_path

SCRIPT = "hr_portal_eg_attendance/static/src/interactions/attendance_weeks.js"
RUNNER = "hr_portal_eg_attendance/tests/attendance_weeks_runner.js"


@tagged("post_install", "-at_install")
class TestWeeksScript(TransactionCase):
    """Runs the real script in Node with a stubbed page, as TestPunchScript does."""

    def _run(self, steps, weeks=3, direction="ltr"):
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is missing: install it (see make rtlcss).")
        process = subprocess.run(
            [node, file_path(RUNNER), file_path(SCRIPT)],
            input=json.dumps({"steps": steps, "weeks": weeks, "direction": direction}),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)

    def _shown(self, steps, **kwargs):
        """The number of the visible week after each step; its title goes with it."""
        shown = []
        for weeks, titles, _disabled in self._run(steps, **kwargs)["states"]:
            self.assertEqual(weeks, titles)
            self.assertEqual(len(weeks), 1)
            shown += weeks
        return shown

    def test_registered(self):
        self.assertEqual(
            self._run([])["registered"],
            [
                [
                    "public.interactions",
                    "hr_portal_eg_attendance.attendance_weeks",
                    "HpeAttendanceWeeks",
                ]
            ],
        )

    def test_buttons_stop_at_both_ends(self):
        steps = ["older", "older", "older", "newer", "newer", "newer"]
        self.assertEqual(self._shown(steps), [1, 2, 2, 1, 0, 0])
        states = self._run(steps)["states"]
        self.assertEqual(
            [state[2] for state in states[:5]],
            [
                ["false", "false"],
                ["true", "false"],
                ["true", "false"],
                ["false", "false"],
                ["false", "true"],
            ],
        )

    def test_swipe_follows_the_direction_of_the_text(self):
        self.assertEqual(self._shown([[80, 5], [80, 5], [-80, 5]]), [1, 2, 1])
        self.assertEqual(
            self._shown([[-80, 5], [-80, 5], [80, 5]], direction="rtl"), [1, 2, 1]
        )

    def test_scrolling_is_no_swipe(self):
        self.assertEqual(self._shown([[30, 0], [80, 60], [0, 200]]), [0, 0, 0])
