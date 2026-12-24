from odoo.tests import tagged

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
