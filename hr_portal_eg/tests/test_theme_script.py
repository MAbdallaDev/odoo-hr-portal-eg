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

SCRIPT = "hr_portal_eg/static/src/interactions/theme_choice.js"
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

    def test_registered_on_the_choices(self):
        seen = self._run_scripts()

        self.assertEqual(seen["selector"], ".o_hpe_appearance")
        self.assertEqual(
            seen["registered"],
            [["public.interactions", "hr_portal_eg.theme_choice", "HpeThemeChoice"]],
        )

    def test_auto_without_a_stored_choice(self):
        seen = self._run_scripts()

        self.assertIsNone(seen["booted"])
        [state] = seen["states"]
        self.assertEqual(state["checked"], ["auto"])
        self.assertEqual((state["theme"], state["stored"]), (None, None))
        self.assertFalse(state["hidden"])

    def test_press_stores_the_choice(self):
        seen = self._run_scripts(steps=["dark", "light"])

        after = seen["states"][1:]
        self.assertEqual([s["theme"] for s in after], ["dark", "light"])
        self.assertEqual([s["stored"] for s in after], ["dark", "light"])
        self.assertEqual([s["checked"] for s in after], [["dark"], ["light"]])

    def test_auto_forgets_the_choice(self):
        seen = self._run_scripts(storage={"hpe_theme": "dark"}, steps=["auto"])

        self.assertEqual(seen["booted"], "dark")
        before, after = seen["states"]
        self.assertEqual(before["checked"], ["dark"])
        self.assertEqual(
            (after["theme"], after["stored"], after["checked"]), (None, None, ["auto"])
        )

    def test_stored_choice_applied_at_once(self):
        for choice in ("light", "dark"):
            with self.subTest(choice=choice):
                seen = self._run_scripts(storage={"hpe_theme": choice})

                self.assertEqual(seen["booted"], choice)
                self.assertEqual(seen["states"][0]["checked"], [choice])

    def test_back_button_after_auto(self):
        """A page kept by the browser drops the choice that was removed since."""
        seen = self._run_scripts(
            storage={"hpe_theme": "dark"}, steps=["forgotten", "pageshow"]
        )

        self.assertIsNone(seen["states"][-1]["theme"])

    def test_other_values_are_ignored(self):
        seen = self._run_scripts(storage={"hpe_theme": "<b>blue</b>"})

        self.assertIsNone(seen["booted"])
        self.assertIsNone(seen["states"][0]["theme"])
        self.assertEqual(seen["states"][0]["checked"], ["auto"])

    def test_storage_blocked(self):
        seen = self._run_scripts(blocked=True, steps=["dark", "light", "auto"])

        self.assertIsNone(seen["booted"])
        after = seen["states"][1:]
        self.assertEqual([s["theme"] for s in after], ["dark", "light", None])
        self.assertEqual([s["checked"] for s in after], [["dark"], ["light"], ["auto"]])
