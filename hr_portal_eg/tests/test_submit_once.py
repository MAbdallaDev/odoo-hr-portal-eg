"""A double click sends a form once (Node with a stubbed form, as TestThemeScript)."""

import json
import shutil
import subprocess

from odoo.tests import TransactionCase, tagged
from odoo.tools import file_path

SCRIPT = "hr_portal_eg/static/src/interactions/submit_once.js"
RUNNER = "hr_portal_eg/tests/submit_once_runner.js"


@tagged("post_install", "-at_install")
class TestSubmitOnce(TransactionCase):
    def test_second_press_sends_nothing(self):
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is missing: install it (see make rtlcss).")
        process = subprocess.run(
            [node, file_path(RUNNER), file_path(SCRIPT)],
            input=json.dumps(["submit", "submit", "pageshow", "submit"]),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(
            json.loads(process.stdout),
            [[True, True], [False, True], [False, False], [True, True]],
        )
