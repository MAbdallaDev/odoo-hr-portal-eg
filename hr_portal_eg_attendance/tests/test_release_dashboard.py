"""The dashboard with the three level 1 addons together (spec 006).

`make test ADDON=hr_portal_eg_attendance` skips these classes. Run them with
`make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance`.
"""

import logging
from datetime import timedelta
from unittest import SkipTest
from unittest.mock import patch

from lxml import html

from odoo import fields
from odoo.tests import tagged

from odoo.addons.hr_portal_eg.controllers.portal import HrPortal
from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon
from odoo.addons.hr_portal_eg.tests.test_dashboard import HPE_DASHBOARD_MAX_QUERIES

from .common import HpeAttendanceMixin

_logger = logging.getLogger(__name__)

LEAVE_ADDON = "hr_portal_eg_leave"


class HpeReleaseCommon(HpeAttendanceMixin, HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Only a test may ask which addons are installed (research D9).
        if cls.env["ir.module.module"]._get(LEAVE_ADDON).state != "installed":
            raise SkipTest(f"needs {LEAVE_ADDON}: run make test without ADDON")
        cls._hpe_attendance_setup()
        cls.annual_type = cls.env["hr.leave.type"].create(
            {
                "name": "HPE Annual",
                "company_id": cls.company_a.id,
                "requires_allocation": True,
                "request_unit": "day",
                "leave_validation_type": "hr",
            }
        )
        cls.env["hr.leave.allocation"].create(
            {
                "name": "HPE Annual",
                "holiday_status_id": cls.annual_type.id,
                "employee_id": cls.employee_a.id,
                "number_of_days": 21,
                "state": "confirm",
                "date_from": fields.Date.today() - timedelta(days=60),
            }
        ).action_approve()
        cls.company_a.hpe_annual_leave_type_id = cls.annual_type
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _keys(self):
        """Keys of the cards and of the tiles, in the order of the page."""
        cards, tiles = HrPortal()._hpe_dashboard_items(self.employee)
        return [card["key"] for card in cards], [tile["key"] for tile in tiles]

    def _page(self):
        response = self.url_open("/my/ess", allow_redirects=False)
        self.assertEqual(response.status_code, 200)
        return response, html.fromstring(response.text)


@tagged("post_install", "-at_install", "hpe_release")
class TestReleaseDashboard(HpeReleaseCommon):
    def test_cards_order(self):
        self.assertEqual(
            self._keys()[0], ["leave_balance", "pending_requests", "attendance_status"]
        )

    def test_tiles_order(self):
        self.assertEqual(
            self._keys()[1],
            ["contract", "department", "profile", "attendance", "time_off"],
        )

    def test_every_dashboard_link_returns_200(self):
        self._hpe_login("hpe_emp_a")
        _response, page = self._page()
        links = [
            link.get("href")
            for name in ("o_hpe_card", "o_hpe_tile")
            for link in page.find_class(name)
        ]
        self.assertEqual(len(links), 3 + 5)
        for url in sorted(set(links)):
            with self.subTest(url=url):
                response = self.url_open(url, allow_redirects=False)
                self.assertEqual(response.status_code, 200)

    def test_without_annual_type(self):
        self.company_a.hpe_annual_leave_type_id = False
        self._hpe_login("hpe_emp_a")
        _response, page = self._page()
        self.assertEqual(self._keys()[0], ["pending_requests", "attendance_status"])
        self.assertEqual(len(page.find_class("o_hpe_card")), 2)

    def test_one_failing_card_keeps_the_others(self):
        for method, logger, left in (
            (
                "_hpe_leave_balance_card",
                "odoo.addons.hr_portal_eg_leave.models.hr_employee_dashboard",
                ["pending_requests", "attendance_status"],
            ),
            (
                "_hpe_attendance_status_card",
                "odoo.addons.hr_portal_eg_attendance.models.hr_employee",
                ["leave_balance", "pending_requests"],
            ),
        ):
            with (
                self.subTest(method=method),
                patch.object(
                    type(self.env["hr.employee"]),
                    method,
                    side_effect=ValueError("secret detail"),
                ),
                self.assertLogs(logger, "ERROR") as logs,
            ):
                self.assertEqual(self._keys()[0], left)
                self.assertEqual(len(logs.records), 1)


@tagged("post_install", "-at_install", "hpe_release", "hpe_security")
class TestReleaseDashboardWage(HpeReleaseCommon):
    def test_wage_never_on_dashboard(self):
        self.company_a.hpe_show_wage = True
        self.employee_a.version_id.write(
            {"contract_date_start": "2026-01-01", "wage": 98765.0}
        )
        self._hpe_login("hpe_emp_a")
        contract = self._hpe_text(self.url_open("/my/ess/contract"))
        self.assertIn("98,765", contract, "the wage is visible where it is allowed")

        response, page = self._page()

        text = self._hpe_text(response)
        self.assertNotIn("98765", text)
        self.assertNotIn("98,765", text)
        cards = page.find_class("o_hpe_card")
        self.assertEqual(len(cards), 3)
        for card in cards:
            self.assertNotIn(self.company_a.currency_id.symbol, card.text_content())


@tagged("post_install", "-at_install", "hpe_release")
class TestReleaseDashboardQueries(HpeReleaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.free_type = cls.env["hr.leave.type"].create(
            {
                "name": "HPE Free",
                "company_id": cls.company_a.id,
                "requires_allocation": False,
                "request_unit": "day",
                "leave_validation_type": "hr",
            }
        )

    def _make_rows(self, numbers):
        """One closed attendance (past) and one pending request (future) per number."""
        now = fields.Datetime.now()
        today = fields.Date.today()
        monday = today - timedelta(days=today.weekday()) + timedelta(weeks=1)
        for number in numbers:
            check_in = now - timedelta(days=number + 1)
            self.env["hr.attendance"].create(
                {
                    "employee_id": self.employee_a.id,
                    "check_in": check_in,
                    "check_out": check_in + timedelta(hours=1),
                }
            )
            week, day = divmod(number, 5)
            date = monday + timedelta(weeks=week, days=day)
            self.env["hr.leave"].create(
                {
                    "employee_id": self.employee_a.id,
                    "holiday_status_id": self.free_type.id,
                    "request_date_from": date,
                    "request_date_to": date,
                }
            )

    def _page_queries(self, pending):
        """Count the queries of the page, with the caches of the records empty."""
        self._page()  # warm up: templates and the caches a new request empties
        self.env.flush_all()
        self.env.invalidate_all()
        before = self.cr.sql_log_count
        _response, page = self._page()
        count = self.cr.sql_log_count - before
        values = [
            " ".join(value.text_content().split())
            for value in page.find_class("o_hpe_card_value")
        ]
        self.assertEqual(values, ["21 days", str(pending), "Not checked in"])
        return count

    def test_query_count_does_not_grow(self):
        self._hpe_login("hpe_emp_a")
        self._make_rows(range(1))
        few = self._page_queries(1)
        self._make_rows(range(1, 25))
        many = self._page_queries(25)
        _logger.info("HPE_DASHBOARD_QUERY_COUNT 1 row: %s, 25 rows: %s", few, many)
        self.assertEqual(many, few)

    def test_query_count_within_bound(self):
        self._hpe_login("hpe_emp_a")
        self._make_rows(range(25))
        count = self._page_queries(25)
        self.assertLessEqual(count, HPE_DASHBOARD_MAX_QUERIES)
