from datetime import timedelta

from odoo import api, fields, models
from odoo.fields import Domain

ATTENDANCE_OFFICER = "hr_attendance.group_hr_attendance_officer"
HPE_CRON_BATCH = 5000
# Cleared by the retention cron; times, mode, browser, matched location and distance
# stay (contracts/methods.md §4).
HPE_CLEARED_NUMBERS = (
    "in_latitude",
    "in_longitude",
    "out_latitude",
    "out_longitude",
    "hpe_in_accuracy_m",
    "hpe_out_accuracy_m",
)
HPE_CLEARED_TEXTS = ("in_location", "out_location", "in_ip_address", "out_ip_address")


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    in_mode = fields.Selection(
        selection_add=[("hpe_portal", "Employee Portal")],
        ondelete={"hpe_portal": "set default"},
    )
    out_mode = fields.Selection(
        selection_add=[("hpe_portal", "Employee Portal")],
        ondelete={"hpe_portal": "set default"},
    )
    hpe_in_work_location_id = fields.Many2one(
        "hr.work.location",
        string="Check-in location",
        readonly=True,
        copy=False,
        ondelete="set null",
        index="btree_not_null",
        groups=ATTENDANCE_OFFICER,
    )
    hpe_in_distance_m = fields.Integer(
        string="Check-in distance (m)",
        readonly=True,
        copy=False,
        groups=ATTENDANCE_OFFICER,
    )
    hpe_in_accuracy_m = fields.Integer(
        string="Check-in accuracy (m)",
        readonly=True,
        copy=False,
        groups=ATTENDANCE_OFFICER,
    )
    hpe_out_work_location_id = fields.Many2one(
        "hr.work.location",
        string="Check-out location",
        readonly=True,
        copy=False,
        ondelete="set null",
        index="btree_not_null",
        groups=ATTENDANCE_OFFICER,
    )
    hpe_out_distance_m = fields.Integer(
        string="Check-out distance (m)",
        readonly=True,
        copy=False,
        groups=ATTENDANCE_OFFICER,
    )
    hpe_out_accuracy_m = fields.Integer(
        string="Check-out accuracy (m)",
        readonly=True,
        copy=False,
        groups=ATTENDANCE_OFFICER,
    )

    hpe_out_external = fields.Boolean(
        string="Off-site check-out",
        readonly=True,
        copy=False,
        groups=ATTENDANCE_OFFICER,
        help="The employee checked out away from every allowed work location. The "
        "distance is the one to the nearest location.",
    )

    def write(self, vals):
        result = super().write(vals)
        # HR entered the real time. Newer builds of Odoo 19 do this themselves, builds
        # before December 2026 keep the mode and the day would stay "missed".
        if vals.get("check_out") and "out_mode" not in vals:
            self.filtered(lambda a: a._hpe_is_missed()).out_mode = "manual"
        return result

    def _hpe_is_missed(self):
        """True for a forgotten check-out that the portal ended without hours; Odoo's
        own absence records have the mode in both fields (spec 018, D24)."""
        self.ensure_one()
        return self.out_mode == "technical" and self.in_mode != "technical"

    @api.model
    def _cron_hpe_clear_old_locations(self):
        # sudo: scheduled cleanup, no user context; bounded by company and cutoff date
        attendances = self.sudo()
        now = fields.Datetime.now()
        companies = attendances.env["res.company"].search(
            [("hpe_location_retention_days", ">", 0)]
        )
        has_data = Domain.OR(
            [
                Domain(name, ">", 0) | Domain(name, "<", 0)
                for name in HPE_CLEARED_NUMBERS
            ]
            + [Domain(name, "!=", False) for name in HPE_CLEARED_TEXTS]
        )
        cleared = dict.fromkeys(HPE_CLEARED_NUMBERS, 0) | dict.fromkeys(
            HPE_CLEARED_TEXTS, False
        )
        for company in companies:
            cutoff = now - timedelta(days=company.hpe_location_retention_days)
            domain = (
                Domain("employee_id.company_id", "=", company.id)
                & Domain("check_in", "<", cutoff)
                & has_data
            )
            attendances.search(domain, limit=HPE_CRON_BATCH).write(cleared)
        return True
