from odoo.tests import tagged
from odoo.tools.misc import format_date

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install")
class TestPageValues(HpeLeaveCommon):
    def _page(self, **kw):
        return self.employee_a.with_user(self.user_a)._hpe_time_off_page_values(**kw)

    def assertPlain(self, value):
        """Only plain values: a template must never receive a record."""
        if isinstance(value, dict):
            for key, item in value.items():
                self.assertIsInstance(key, str)
                self.assertPlain(item)
        elif isinstance(value, list):
            for item in value:
                self.assertPlain(item)
        else:
            self.assertIn(type(value), (str, int, float, bool), value)

    def test_empty(self):
        values = self._page()
        self.assertEqual(values["rows"], [])
        self.assertEqual(values["total"], 0)
        self.assertEqual(values["page"], 1)
        self.assertEqual(values["step"], 20)
        self.assertEqual(len(values["balances"]), 1)

    def test_rows_of_other_employee_excluded(self):
        day = self._hpe_day(0)
        self._hpe_make_leave(self.employee_b, self.type_free, day, day)
        values = self._page()
        self.assertEqual((values["rows"], values["total"]), ([], 0))

    def test_order_start_date_desc(self):
        leaves = [
            self._hpe_make_leave(
                self.employee_a, self.type_free, self._hpe_day(day), self._hpe_day(day)
            )
            for day in (1, 3, 0)
        ]
        rows = self._page()["rows"]
        self.assertEqual(
            [row["id"] for row in rows], [leaves[1].id, leaves[0].id, leaves[2].id]
        )

    def test_row_shape(self):
        start, end = self._hpe_day(0), self._hpe_day(2)
        leave = self._hpe_make_leave(self.employee_a, self.type_free, start, end)
        self.assertEqual(
            self._page()["rows"],
            [
                {
                    "id": leave.id,
                    "type_name": "HPE Free",
                    "date_from": format_date(self.env, start),
                    "date_to": format_date(self.env, end),
                    "duration": "3 days",
                    "period_text": "",
                    "portal_status": "pending",
                    "status_label": "Pending",
                    "state_label": "To Approve",
                    "schedule_label": "",
                    "schedule_note": "",
                    "url": f"/my/ess/time-off/{leave.id}",
                }
            ],
        )

    def test_status_labels(self):
        expected = {
            "confirm": "Pending",
            "validate1": "Pending",
            "validate": "Approved",
            "refuse": "Refused",
            "cancel": "Cancelled",
        }
        by_id = {}
        for week, (state, label) in enumerate(expected.items(), 1):
            day = self._hpe_day(0, weeks=week)
            leave = self._hpe_make_leave(
                self.employee_a, self.type_free, day, day, state=state
            )
            by_id[leave.id] = label
        rows = self._page()["rows"]
        self.assertEqual({row["id"]: row["status_label"] for row in rows}, by_id)

    def test_pagination(self):
        for week in range(1, 6):
            for offset in range(5):
                day = self._hpe_day(offset, weeks=week)
                self._hpe_make_leave(self.employee_a, self.type_free, day, day)
        first, second = self._page(page=1), self._page(page=2)
        self.assertEqual((len(first["rows"]), first["total"]), (20, 25))
        self.assertEqual((len(second["rows"]), second["total"]), (5, 25))
        ids = {row["id"] for row in first["rows"] + second["rows"]}
        self.assertEqual(len(ids), 25)
        # A page beyond the end is empty, not an error.
        beyond = self._page(page=3)
        self.assertEqual((beyond["rows"], beyond["total"]), ([], 25))

    def test_rows_are_plain_values(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(0)
        )
        self.assertPlain(self._page())

    def test_can_request_authorization(self):
        self.assertIs(self._page()["can_request_authorization"], True)
        self.company_a.hpe_authorization_type_id = False
        self.assertIs(self._page()["can_request_authorization"], False)
