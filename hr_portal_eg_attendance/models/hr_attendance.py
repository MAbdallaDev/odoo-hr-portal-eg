from odoo import fields, models

ATTENDANCE_OFFICER = "hr_attendance.group_hr_attendance_officer"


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
