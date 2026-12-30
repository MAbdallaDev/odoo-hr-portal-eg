from datetime import timedelta
from unittest.mock import patch

from odoo.tests import tagged
from odoo.tools.misc import format_date

from ..models.hr_leave import HPE_LEAVE_STATUS_MAP
from .common import HpeLeaveCommon


@tagged("post_install", "-at_install")
class TestStatusMapping(HpeLeaveCommon):
    def test_status_map_all_states(self):
        self.assertEqual(
            HPE_LEAVE_STATUS_MAP,
            {
                "confirm": "pending",
                "validate1": "pending",
                "validate": "approved",
                "refuse": "refused",
                "cancel": "cancelled",
            },
        )
        selection = dict(self.env["hr.leave"]._fields["state"].selection)
        self.assertEqual(set(HPE_LEAVE_STATUS_MAP), set(selection))

    def test_portal_status_per_leave(self):
        for week, (state, expected) in enumerate(HPE_LEAVE_STATUS_MAP.items(), 1):
            day = self._hpe_day(0, weeks=week)
            leave = self._hpe_make_leave(
                self.employee_a, self.type_free, day, day, state=state
            )
            with self.subTest(state=state):
                self.assertEqual(leave.state, state)
                self.assertEqual(leave._hpe_portal_status(), expected)

    def test_state_labels(self):
        labels = self.env["hr.leave"].sudo()._hpe_time_off_state_labels()
        self.assertEqual(labels["confirm"], "To Approve")
        self.assertEqual(labels["validate1"], "Second Approval")
        self.assertEqual(set(labels), set(HPE_LEAVE_STATUS_MAP))


@tagged("post_install", "-at_install", "hpe_security")
class TestDetailValues(HpeLeaveCommon):
    def _detail(self, leave):
        return self.employee_a.with_user(self.user_a)._hpe_leave_detail_values(leave.id)

    def _own_leave(self, leave_type=None, start=0, end=None, **kw):
        end = start if end is None else end
        return self._hpe_make_leave(
            self.employee_a,
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **kw,
        )

    def _on_day(self, day):
        """Pretend that `day` is today for the employee."""
        return patch.object(
            self.env.registry["hr.employee"], "_hpe_today", return_value=day
        )

    def test_foreign_leave_returns_none(self):
        day = self._hpe_day(0)
        leave = self._hpe_make_leave(self.employee_b, self.type_free, day, day)
        self.assertIsNone(self._detail(leave))

    def test_shape(self):
        leave = self._own_leave(end=1)
        values = self._detail(leave)
        self.assertEqual(
            values,
            {
                "id": leave.id,
                "type_name": "HPE Free",
                "date_from": format_date(self.env, self._hpe_day(0)),
                "date_to": format_date(self.env, self._hpe_day(1)),
                "period_text": "",
                "is_authorization": False,
                "left_text": "",
                "duration": "2 days",
                "portal_status": "pending",
                "status_label": "Pending",
                "state_label": "To Approve",
                "schedule_label": "",
                "schedule_note": "",
                "description": "",
                "attachments": [],
                "can_withdraw": True,
                "can_cancel": False,
                "created": format_date(self.env, leave.create_date),
            },
        )

    def test_description_returned(self):
        leave = self._own_leave(private_name="Family visit")
        self.assertEqual(self._detail(leave)["description"], "Family visit")

    def test_attachment_id_and_name_only(self):
        leave = self._own_leave()
        file = (
            self.env["ir.attachment"]
            .with_user(self.user_a)
            .sudo()
            .create(
                {
                    "name": "proof.pdf",
                    "raw": b"%PDF-1.4",
                    "res_model": "hr.leave",
                    "res_id": leave.id,
                }
            )
        )
        self.assertEqual(
            self._detail(leave)["attachments"], [{"id": file.id, "name": "proof.pdf"}]
        )

    def test_attachment_of_hr_not_shown(self):
        """A file that HR put on the request or in an internal note stays with HR."""
        leave = self._own_leave()
        self.env["ir.attachment"].with_user(self.user_officer).sudo().create(
            {
                "name": "internal-note.pdf",
                "raw": b"%PDF-1.4",
                "res_model": "hr.leave",
                "res_id": leave.id,
            }
        )
        self.assertEqual(self._detail(leave)["attachments"], [])

    def test_period_text_half_day(self):
        cases = (
            ("am", "am", "Morning"),
            ("pm", "pm", "Afternoon"),
            ("am", "pm", ""),
        )
        for week, (start, end, expected) in enumerate(cases, 1):
            day = self._hpe_day(0, weeks=week)
            leave = self._hpe_make_leave(
                self.employee_a,
                self.type_half,
                day,
                day,
                request_date_from_period=start,
                request_date_to_period=end,
            )
            with self.subTest(start=start, end=end):
                self.assertEqual(self._detail(leave)["period_text"], expected)

    def test_period_text_hours(self):
        leave = self._own_leave(
            self.type_hours, request_hour_from=8, request_hour_to=10.5
        )
        values = self._detail(leave)
        self.assertEqual(values["period_text"], "08:00 to 10:30")
        self.assertIs(values["is_authorization"], True)

    def _matrix(self, key, allowed_states):
        for week, state in enumerate(HPE_LEAVE_STATUS_MAP, 1):
            start = self._hpe_day(0, weeks=week)
            leave = self._hpe_make_leave(
                self.employee_a, self.type_free, start, start, state=state
            )
            for label, days, open_day in (
                ("tomorrow", -1, True),
                ("today", 0, True),
                ("yesterday", 1, False),
            ):
                with (
                    self.subTest(state=state, start=label),
                    self._on_day(start + timedelta(days=days)),
                ):
                    self.assertIs(
                        self._detail(leave)[key], open_day and state in allowed_states
                    )

    def test_can_withdraw_matrix(self):
        self._matrix("can_withdraw", ("confirm",))

    def test_can_cancel_matrix(self):
        self._matrix("can_cancel", ("validate1", "validate"))

    def test_today_is_employee_timezone(self):
        """The guards follow the employee's own day, not the server's."""
        pending = self._own_leave()
        approved = self._own_leave(start=1, state="validate")
        for leave in (pending, approved):
            with self._on_day(leave.request_date_from + timedelta(days=1)):
                values = self._detail(leave)
            self.assertFalse(values["can_withdraw"] or values["can_cancel"])
