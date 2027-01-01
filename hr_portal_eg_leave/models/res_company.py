from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = "res.company"

    hpe_annual_leave_type_id = fields.Many2one(
        "hr.leave.type",
        string="Annual Leave Type",
        ondelete="set null",
        copy=False,
        check_company=False,
        help="Time off type whose remaining balance is shown on the Employee Portal "
        "dashboard.",
    )
    hpe_authorization_type_id = fields.Many2one(
        "hr.leave.type",
        string="Authorization Type",
        ondelete="set null",
        copy=False,
        check_company=False,
        help="Time off type counted in hours that employees use to request an "
        "authorization on the portal. Empty: no authorization button.",
    )
    hpe_authorization_min_hours = fields.Float(
        string="Shortest Authorization (hours)", default=1.0
    )
    hpe_authorization_max_hours = fields.Float(
        string="Longest Authorization (hours)", default=3.0
    )
    hpe_authorization_notice_hours = fields.Float(
        string="Ask for an Authorization Before (hours)",
        default=1.0,
        help="An authorization on the portal must be asked for at least this long "
        "before it starts. 0: until it starts.",
    )
    hpe_authorization_days_ahead = fields.Integer(
        string="Authorization Up To (working days ahead)",
        default=1,
        help="How many working days after today an authorization on the portal can be "
        "for. 0: today only. A later day is a request for time off.",
    )
    hpe_time_off_today_hours = fields.Float(
        string="Time Off for Today Until (hours before the end)",
        default=3.0,
        help="On the portal, time off can start today as long as this many hours of "
        "the working day are left. Later, the day is closed in the calendar. "
        "0: until the end of the working day.",
    )

    _hpe_authorization_hours_check = models.Constraint(
        "CHECK(hpe_authorization_min_hours > 0"
        " AND hpe_authorization_max_hours >= hpe_authorization_min_hours"
        " AND hpe_authorization_max_hours <= 24)",
        "The authorization hours are not valid.",
    )
    _hpe_authorization_notice_check = models.Constraint(
        "CHECK(hpe_authorization_notice_hours >= 0"
        " AND hpe_authorization_notice_hours <= 24)",
        "The time before an authorization must be from 0 to 24 hours.",
    )
    _hpe_authorization_days_check = models.Constraint(
        "CHECK(hpe_authorization_days_ahead >= 0"
        " AND hpe_authorization_days_ahead <= 20)",
        "The working days of an authorization must be from 0 to 20.",
    )
    _hpe_time_off_today_check = models.Constraint(
        "CHECK(hpe_time_off_today_hours >= 0 AND hpe_time_off_today_hours <= 24)",
        "The hours left for time off today must be from 0 to 24.",
    )

    @api.constrains("hpe_annual_leave_type_id")
    def _check_hpe_annual_leave_type_company(self):
        for company in self:
            # sudo: the constraint runs for a settings user who may not read every type
            leave_type_sudo = company.hpe_annual_leave_type_id.sudo()
            if leave_type_sudo.company_id and leave_type_sudo.company_id != company:
                raise ValidationError(
                    self.env._(
                        "The annual leave type must be shared or belong "
                        "to this company."
                    )
                )

    @api.constrains("hpe_authorization_type_id")
    def _check_hpe_authorization_type(self):
        for company in self:
            # sudo: the constraint runs for a settings user who may not read every type
            leave_type_sudo = company.hpe_authorization_type_id.sudo()
            if not leave_type_sudo:
                continue
            if leave_type_sudo.company_id and leave_type_sudo.company_id != company:
                raise ValidationError(
                    self.env._(
                        "The authorization type must be shared or belong "
                        "to this company."
                    )
                )
            if leave_type_sudo.request_unit != "hour":
                raise ValidationError(
                    self.env._("The authorization type must be counted in hours.")
                )
