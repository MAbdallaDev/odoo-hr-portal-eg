"""Dashboard of spec 006: cleaned cards, isolation of failures, hostile values."""

from unittest.mock import patch

import psycopg2
from lxml import html

from odoo.tests import tagged

from ..controllers.portal import HrPortal
from .common_access import HpeAccessCommon, HpeAccessHttpCommon

# Upper bound of `GET /my/ess` with the three level 1 addons (G-L1-089). The test
# that counts is TestReleaseDashboardQueries in hr_portal_eg_attendance.
HPE_DASHBOARD_MAX_QUERIES = 80

PORTAL_LOGGER = "odoo.addons.hr_portal_eg.controllers.portal"


def _card(**vals):
    return {
        "key": "card",
        "sequence": 10,
        "title": "Card title",
        "value": "Card value",
        "subtitle": "Card subtitle",
        "url": "/my/ess/profile",
        "tone": "neutral",
        **vals,
    }


def _tile(**vals):
    return {
        "key": "profile",
        "sequence": 10,
        "title": "Tile title",
        "url": "/my/ess/profile",
        "icon": "fa-user",
        "badge": False,
        **vals,
    }


class HpeDashboardHooksMixin:
    """Replace the two dashboard hooks of hr.employee for one block of code."""

    def _patch_hook(self, name, **mock_args):
        return patch.object(type(self.env["hr.employee"]), name, **mock_args)

    def _patch_cards(self, **mock_args):
        return self._patch_hook("_hpe_dashboard_cards", **mock_args)

    def _patch_tiles(self, **mock_args):
        return self._patch_hook("_hpe_service_tiles", **mock_args)


@tagged("post_install", "-at_install")
class TestDashboardCards(HpeDashboardHooksMixin, HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def _cards(self, cards):
        with self._patch_cards(return_value=cards), self._patch_tiles(return_value=[]):
            return HrPortal()._hpe_dashboard_items(self.employee_a)[0]

    def test_unknown_tone_becomes_neutral(self):
        for tone in ("good", None, 'x" onclick="', ["success"]):
            with self.subTest(tone=tone):
                self.assertEqual(self._cards([_card(tone=tone)])[0]["tone"], "neutral")

    def test_known_tones_kept(self):
        for tone in ("neutral", "success", "warning", "danger"):
            with self.subTest(tone=tone):
                self.assertEqual(self._cards([_card(tone=tone)])[0]["tone"], tone)

    def test_card_with_bad_url_dropped(self):
        bad_urls = [
            "https://evil.test",
            "//evil.test",
            "/web",
            "javascript:x",
            "/my/essfoo",
            "/my/ess/../web",
            None,
        ]
        cards = [_card(key=f"bad-{i}", url=url) for i, url in enumerate(bad_urls)]
        no_url = _card(key="no-url")
        del no_url["url"]

        result = self._cards([*cards, no_url, _card(key="good")])

        self.assertEqual([card["key"] for card in result], ["good"])

    def test_card_values_are_text(self):
        for raw, text in ((None, ""), (0, "0"), (3, "3")):
            with self.subTest(raw=raw):
                card = self._cards([_card(title=raw, value=raw, subtitle=raw)])[0]
                self.assertEqual(
                    (card["title"], card["value"], card["subtitle"]), (text,) * 3
                )

    def test_not_a_dict_dropped(self):
        result = self._cards([None, "card", ["key"], _card(key="good")])

        self.assertEqual([card["key"] for card in result], ["good"])

    def test_input_not_changed(self):
        card = _card(tone="good", value=3, subtitle=None)
        before = dict(card)

        result = self._cards([card])

        self.assertEqual(card, before)
        self.assertIsNot(result[0], card)


@tagged("post_install", "-at_install")
class TestDashboardFailures(HpeDashboardHooksMixin, HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def setUp(self):
        super().setUp()
        self._hpe_login("hpe_emp_a")

    def _get(self, url="/my/ess"):
        """Open a page where a hook fails; return it with the messages of the log."""
        with self.assertLogs(PORTAL_LOGGER, "ERROR") as logs:
            response = self.url_open(url, allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("secret detail", response.text)
        return html.fromstring(response.text), [
            record.getMessage() for record in logs.records
        ]

    def test_card_failure_isolated(self):
        with (
            self._patch_cards(side_effect=ValueError("secret detail")),
            self._patch_tiles(return_value=[_tile()]),
        ):
            page, _messages = self._get()

        self.assertFalse(page.find_class("o_hpe_cards"))
        self.assertEqual(len(page.find_class("o_hpe_tile")), 1)

    def test_tile_failure_shows_empty_state(self):
        with (
            self._patch_cards(return_value=[_card()]),
            self._patch_tiles(side_effect=ValueError("secret detail")),
        ):
            page, _messages = self._get()

        self.assertEqual(len(page.find_class("o_hpe_card")), 1)
        self.assertFalse(page.find_class("o_hpe_tile"))
        self.assertIn(
            "No services are available for you yet. Please contact HR.",
            " ".join(page.find_class("o_hpe_empty")[0].text_content().split()),
        )

    def test_tile_failure_on_other_page(self):
        with self._patch_tiles(side_effect=ValueError("secret detail")):
            page, _messages = self._get("/my/ess/profile")

        self.assertFalse(page.find_class("o_hpe_nav"))
        self.assertTrue(page.find_class("o_hpe_page"))

    def test_failure_log_has_id_only(self):
        with (
            self._patch_cards(side_effect=ValueError("secret detail")),
            self._patch_tiles(return_value=[]),
        ):
            _page, messages = self._get()

        self.assertEqual(
            messages,
            [
                "Dashboard hook _hpe_dashboard_cards failed for employee "
                f"{self.employee_a.id}"
            ],
        )
        self.assertNotIn(self.employee_a.name, messages[0])

    def test_database_error_is_not_swallowed(self):
        error = psycopg2.errors.ReadOnlySqlTransaction
        for failing, working in (
            (self._patch_cards, self._patch_tiles),
            (self._patch_tiles, self._patch_cards),
        ):
            with (
                self.subTest(hook=failing.__name__),
                failing(side_effect=error("read-only transaction")),
                working(return_value=[]),
                self.assertRaises(error),
            ):
                HrPortal()._hpe_dashboard_items(self.employee_a)


@tagged("post_install", "-at_install")
class TestDashboardHostileValues(HpeDashboardHooksMixin, HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()

    def _render(self, card):
        self._hpe_login("hpe_emp_a")
        with self._patch_cards(return_value=[card]):
            response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        return response.text

    def test_card_values_are_escaped(self):
        for hostile in ('<script>alert("x")</script>', '"><img src=x>'):
            with self.subTest(hostile=hostile):
                text = self._render(
                    _card(
                        key=hostile,
                        title=hostile,
                        value=hostile,
                        subtitle=hostile,
                        tone=hostile,
                    )
                )

                self.assertNotIn(hostile, text)
                card = html.fromstring(text).find_class("o_hpe_card")[0]
                self.assertEqual(card.get("class"), "o_hpe_card o_hpe_card_neutral")
                self.assertEqual(card.text_content().count(hostile), 3)

    def test_card_text_in_bdi(self):
        page = html.fromstring(self._render(_card()))

        for name, text in (("value", "Card value"), ("subtitle", "Card subtitle")):
            with self.subTest(name=name):
                span = page.find_class(f"o_hpe_card_{name}")[0]
                self.assertEqual(span.xpath("./bdi/text()"), [text])
