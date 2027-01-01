from unittest.mock import patch

from lxml import html

from odoo.tests import tagged

from ..models import hr_employee as hpe_employee_model
from ..models.hr_employee_profile import HrEmployee as HpeProfileEmployee
from .common_profile import HpeProfileHttpCommon


@tagged("post_install", "-at_install")
class TestProfileTiles(HpeProfileHttpCommon):
    def _tiles(self):
        # The tiles of this spec only: addons installed later (spec 004 and on)
        # override the hook again and add their own tiles.
        return HpeProfileEmployee._hpe_service_tiles(self.employee_a)

    def test_three_tiles(self):
        tiles = self._tiles()
        self.assertEqual(
            tiles,
            [
                {
                    "key": "contract",
                    "sequence": 10,
                    "title": "My Contract",
                    "url": "/my/ess/contract",
                    "icon": "fa-file-text-o",
                    "badge": False,
                },
                {
                    "key": "department",
                    "sequence": 20,
                    "title": "My Department",
                    "url": "/my/ess/department",
                    "icon": "fa-sitemap",
                    "badge": False,
                },
                {
                    "key": "profile",
                    "sequence": 30,
                    "title": "My Profile",
                    "url": "/my/ess/profile",
                    "icon": "fa-user",
                    "badge": False,
                },
            ],
        )

    def test_appends_to_super(self):
        extra = {
            "key": "extra",
            "sequence": 1,
            "title": "Extra",
            "url": "/my/ess",
            "icon": "fa-star",
            "badge": False,
        }
        with patch.object(
            hpe_employee_model.HrEmployee,
            "_hpe_service_tiles",
            return_value=[extra],
        ):
            tiles = self._tiles()
        self.assertEqual(len(tiles), 4)
        self.assertEqual(tiles[0], extra)
        self.assertEqual(
            [tile["key"] for tile in tiles[1:]],
            ["contract", "department", "profile"],
        )

    def test_dashboard_shows_tiles_in_order(self):
        self._hpe_login("hpe_emp_a")
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        document = html.fromstring(response.text)
        tiles = document.xpath(
            "//div[contains(concat(' ', normalize-space(@class), ' '),"
            " ' o_hpe_tiles ')]/div[contains(concat(' ', normalize-space"
            "(@class), ' '), ' col-4 ')]"
        )
        # Every tile of the hook is shown, also those of addons installed later.
        self.assertEqual(len(tiles), len(self.employee_a._hpe_service_tiles()))
        titles = [tile.text_content().strip() for tile in tiles]
        positions = []
        for title in ("My Contract", "My Department", "My Profile"):
            found = [index for index, text in enumerate(titles) if title in text]
            self.assertTrue(found, title)
            # Among the tiles only: the menu in the header holds "My Profile" too.
            positions.append(found[0])
        self.assertEqual(positions, sorted(positions))

    def test_every_tile_url_returns_200(self):
        self._hpe_login("hpe_emp_a")
        for tile in self._tiles():
            with self.subTest(url=tile["url"]):
                response = self.url_open(tile["url"], allow_redirects=False)
                self.assertEqual(response.status_code, 200)

    def test_tiles_have_no_badge_or_money(self):
        tiles = self._tiles()
        text = repr(tiles)
        for tile in tiles:
            self.assertIs(tile["badge"], False)
        for marker in ("5,233", "5233", "7,311", "9,477", "wage", "salary"):
            self.assertNotIn(marker, text.lower())
        self._hpe_login("hpe_emp_a")
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        text = self._hpe_text(response)
        for marker in ("5,233", "5233", "7,311", "9,477"):
            self.assertNotIn(marker, text)

    def test_tile_urls_pass_spec_002_filter(self):
        for tile in self._tiles():
            with self.subTest(key=tile["key"]):
                self.assertTrue(tile["url"].startswith("/my/ess/"))
