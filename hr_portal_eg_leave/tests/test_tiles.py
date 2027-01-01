from unittest.mock import patch

from lxml import html

from odoo.tests import tagged
from odoo.tools.translate import code_translations

from odoo.addons.hr_portal_eg.models.hr_employee import HrEmployee as HpeCoreEmployee

from .common import HpeLeaveHttpCommon

EXTRA = {
    "key": "extra",
    "sequence": 1,
    "title": "Extra",
    "url": "/my/ess",
    "icon": "fa-star",
    "badge": False,
}


@tagged("post_install", "-at_install")
class TestTimeOffTile(HpeLeaveHttpCommon):
    def _tiles(self, **context):
        employee = self.employee_a.with_user(self.user_a).with_context(**context)
        return {tile["key"]: tile for tile in employee._hpe_service_tiles()}

    def test_tile_appended_to_super(self):
        with patch.object(
            HpeCoreEmployee, "_hpe_service_tiles", lambda employee: [dict(EXTRA)]
        ):
            tiles = self._tiles()
        self.assertEqual(tiles["extra"], EXTRA)
        self.assertIn("time_off", tiles)

    def test_tile_shape(self):
        self.assertEqual(
            self._tiles()["time_off"],
            {
                "key": "time_off",
                "sequence": 50,
                "title": "Time Off",
                "url": "/my/ess/time-off",
                "icon": "fa-calendar",
                "badge": False,
            },
        )

    def test_tile_title_translated_string(self):
        self.env["res.lang"]._activate_lang("ar_001")

        def translations(_self, module, lang):
            if (module, lang) == ("hr_portal_eg_leave", "ar_001"):
                return {"Time Off": "الإجازات"}
            return {}

        with patch.object(
            type(code_translations), "get_python_translations", translations
        ):
            title = self._tiles(lang="ar_001")["time_off"]["title"]
        self.assertIsInstance(title, str)
        self.assertEqual(title, "الإجازات")

    def test_dashboard_page_links_to_time_off(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        # The leave cards of spec 006 link to the same page.
        links = page.xpath(
            "//main//a[@href='/my/ess/time-off'][contains(@class, 'o_hpe_tile')]"
        )
        self.assertEqual(len(links), 1)
        self.assertIn("Time Off", links[0].text_content())
