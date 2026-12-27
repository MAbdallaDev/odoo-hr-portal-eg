"""Leave cards of the dashboard (spec 006): annual balance and pending requests."""

from unittest.mock import patch

import psycopg2

from odoo.tests import tagged

from odoo.addons.hr_portal_eg.models.hr_employee import HrEmployee as HrEmployeeCore

from .common import HpeLeaveCommon

MODEL_LOGGER = "odoo.addons.hr_portal_eg_leave.models.hr_employee_dashboard"


@tagged("post_install", "-at_install")
class TestLeaveCards(HpeLeaveCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a.hpe_annual_leave_type_id = cls.type_paid
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _cards(self):
        """The cards of this addon, by key."""
        return {
            card["key"]: card
            for card in self.employee._hpe_dashboard_cards()
            if card["key"] in ("leave_balance", "pending_requests")
        }

    def _patch(self, method, **mock_args):
        return patch.object(type(self.env["hr.employee"]), method, **mock_args)

    def _balance_card(self, remaining, unit="days"):
        balance = {"remaining": remaining, "pending": 0.0, "unit": unit}
        with self._patch("_hpe_annual_leave_balance", return_value=balance):
            return self._cards()["leave_balance"]

    def test_balance_card_positive(self):
        self._hpe_make_leave(
            self.employee_a,
            self.type_paid,
            self._hpe_day(0),
            self._hpe_day(2),
            state="validate",
        )
        card = self._cards()["leave_balance"]
        self.assertEqual(card["value"], "7 days")
        self.assertEqual(card["tone"], "neutral")
        self.assertEqual(card["subtitle"], "Available")

    def test_balance_card_names_pending_days(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(2)
        )
        card = self._cards()["leave_balance"]
        self.assertEqual(card["value"], "10 days")
        self.assertEqual(card["subtitle"], "3 days pending approval")

    def test_balance_card_without_allocation_is_zero(self):
        self.company_a.hpe_annual_leave_type_id = self.type_noalloc
        card = self._cards()["leave_balance"]
        self.assertEqual(card["value"], "0 days")
        self.assertEqual(card["tone"], "warning")

    def test_balance_card_negative_is_danger(self):
        card = self._balance_card(-1.0)
        self.assertEqual(card["value"], "-1 days")
        self.assertEqual(card["tone"], "danger")

    def test_balance_card_rounding(self):
        for remaining in (0.001, -0.001):
            with self.subTest(remaining=remaining):
                card = self._balance_card(remaining)
                self.assertEqual(card["value"], "0 days")
                self.assertEqual(card["tone"], "warning")

    def test_hours_type_shows_hours(self):
        self.assertEqual(self._balance_card(12.0, "hours")["value"], "12 hours")

    def test_no_balance_card_when_none(self):
        moved = self._hpe_new_type("HPE Moved", requires_allocation=True)
        self.company_a.hpe_annual_leave_type_id = moved
        # The company constraint does not run again when the type changes.
        moved.company_id = self.company_b
        self.assertEqual(list(self._cards()), ["pending_requests"])
        archived = self._hpe_new_type("HPE Old", requires_allocation=True)
        for name, leave_type in (
            ("no type", self.env["hr.leave.type"]),
            ("archived", archived),
        ):
            with self.subTest(name):
                self.company_a.hpe_annual_leave_type_id = leave_type
                leave_type.active = False
                self.assertEqual(list(self._cards()), ["pending_requests"])

    def test_pending_card_counts(self):
        for number, state in enumerate(
            ("confirm", "validate1", "validate", "refuse", "cancel")
        ):
            self._hpe_make_leave(
                self.employee_a,
                self.type_free,
                self._hpe_day(number),
                self._hpe_day(number),
                state=state,
            )
        self._hpe_make_leave(
            self.employee_b, self.type_free, self._hpe_day(0), self._hpe_day(0)
        )
        self.assertEqual(self._cards()["pending_requests"]["value"], "2")

    def test_pending_card_tones(self):
        card = self._cards()["pending_requests"]
        self.assertEqual((card["value"], card["tone"]), ("0", "neutral"))
        self._hpe_make_leave(
            self.employee_a, self.type_free, self._hpe_day(0), self._hpe_day(0)
        )
        card = self._cards()["pending_requests"]
        self.assertEqual((card["value"], card["tone"]), ("1", "warning"))

    def test_cards_shape(self):
        self.assertEqual(
            self._cards(),
            {
                "leave_balance": {
                    "key": "leave_balance",
                    "sequence": 10,
                    "title": "Annual leave balance",
                    "value": "10 days",
                    "subtitle": "Available",
                    "url": "/my/ess/time-off",
                    "tone": "neutral",
                },
                "pending_requests": {
                    "key": "pending_requests",
                    "sequence": 20,
                    "title": "Pending requests",
                    "value": "0",
                    "subtitle": "Waiting for approval",
                    "url": "/my/ess/time-off",
                    "tone": "neutral",
                },
            },
        )

    def test_cards_after_super(self):
        core_card = {"key": "core", "url": "/my/ess"}
        with patch.object(
            HrEmployeeCore, "_hpe_dashboard_cards", lambda _: [core_card]
        ):
            keys = [card["key"] for card in self.employee._hpe_dashboard_cards()]
        self.assertEqual(keys[0], "core")
        self.assertLess(keys.index("leave_balance"), keys.index("pending_requests"))

    def test_each_card_is_isolated(self):
        for method, other in (
            ("_hpe_leave_balance_card", "pending_requests"),
            ("_hpe_pending_requests_card", "leave_balance"),
        ):
            with (
                self.subTest(method=method),
                self._patch(method, side_effect=ValueError("secret detail")),
                self.assertLogs(MODEL_LOGGER, "ERROR") as logs,
            ):
                self.assertEqual(list(self._cards()), [other])
                self.assertEqual(
                    [record.getMessage() for record in logs.records],
                    [
                        f"Dashboard card {method} failed for employee "
                        f"{self.employee_a.id}"
                    ],
                )

    def test_database_error_is_raised(self):
        error = psycopg2.errors.SerializationFailure
        for method in ("_hpe_leave_balance_card", "_hpe_pending_requests_card"):
            with (
                self.subTest(method=method),
                self._patch(method, side_effect=error("retry")),
                self.assertRaises(error),
            ):
                self.employee._hpe_dashboard_cards()
