"""Runs the two scripts of dark mode in Node with a stubbed browser (FR-005, FR-006).

Node is needed anyway for rtlcss. Without it these tests fail on purpose: nothing
else proves what the button does.
"""

import json
import shutil
import subprocess

from lxml import html

from odoo.tests import tagged
from odoo.tools import file_path

from .common import HpeHttpCommon

SCRIPT = "hr_portal_eg/static/src/interactions/theme_toggle.js"
RUNNER = "hr_portal_eg/tests/theme_runner.js"


@tagged("post_install", "-at_install")
class TestThemeScript(HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")
        page = html.fromstring(self.url_open("/my/ess").text)
        [script] = page.xpath("//script[@id='hpe_theme_boot']")
        self.boot = script.text

    def _run_scripts(self, **scenario):
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is missing: install it (see make rtlcss).")
        process = subprocess.run(
            [node, file_path(RUNNER), file_path(SCRIPT)],
            input=json.dumps({"boot": self.boot, **scenario}),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads(process.stdout)

    def test_registered_on_the_button(self):
        seen = self._run_scripts()

        self.assertEqual(seen["selector"], ".o_hpe_theme_toggle")
        self.assertEqual(
            seen["registered"],
            [["public.interactions", "hr_portal_eg.theme_toggle", "HpeThemeToggle"]],
        )

    def test_follows_the_device_until_a_press(self):
        seen = self._run_scripts(steps=["device:dark", "device:light"])

        self.assertIsNone(seen["booted"])
        self.assertEqual([s["pressed"] for s in seen["states"]],
                         ["false", "true", "false"])  # fmt: skip
        for state in seen["states"]:
            self.assertEqual((state["theme"], state["stored"]), (None, None))
            self.assertFalse(state["hidden"])

    def test_press_stores_the_choice(self):
        for device_dark, choices in ((False, ["dark", "light"]),
                                     (True, ["light", "dark"])):  # fmt: skip
            with self.subTest(device_dark=device_dark):
                seen = self._run_scripts(
                    device_dark=device_dark, steps=["press", "press"]
                )

                after = seen["states"][1:]
                self.assertEqual([s["theme"] for s in after], choices)
                self.assertEqual([s["stored"] for s in after], choices)

    def test_state_is_more_than_colour(self):
        seen = self._run_scripts(steps=["press"])

        self.assertEqual(
            [(s["pressed"], s["icons"]) for s in seen["states"]],
            [("false", ["fa-moon-o"]), ("true", ["fa-sun-o"])],
        )

    def test_stored_choice_applied_at_once(self):
        for choice, device_dark in (("light", True), ("dark", False)):
            with self.subTest(choice=choice):
                seen = self._run_scripts(
                    storage={"hpe_theme": choice},
                    device_dark=device_dark,
                    steps=["device:dark"],
                )

                self.assertEqual(seen["booted"], choice)
                pressed = str(choice == "dark").lower()
                self.assertEqual(
                    [s["pressed"] for s in seen["states"]], [pressed, pressed]
                )

    def test_other_values_are_ignored(self):
        seen = self._run_scripts(storage={"hpe_theme": "<b>blue</b>"})

        self.assertIsNone(seen["booted"])
        self.assertIsNone(seen["states"][0]["theme"])

    def test_storage_blocked(self):
        seen = self._run_scripts(blocked=True, steps=["press", "press"])

        self.assertIsNone(seen["booted"])
        self.assertEqual([s["theme"] for s in seen["states"]], [None, "dark", "light"])
