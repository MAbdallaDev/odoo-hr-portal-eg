# Spec 002 fixes the wizard path at models/hr_portal_access_wizard.py.
# pylint: disable=no-wizard-in-models
from odoo import api, fields, models, tools


class HrPortalAccessWizard(models.TransientModel):
    _name = "hr.portal.access.wizard"
    _description = "Grant Portal Access"

    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        readonly=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one("res.company", related="employee_id.company_id")
    user_id = fields.Many2one(
        "res.users",
        compute="_compute_user_id",
        string="Existing User",
    )
    login = fields.Char(
        compute="_compute_login",
        store=True,
        readonly=False,
        string="Login (Email)",
    )
    send_invitation = fields.Boolean(default=True, string="Send Invitation Email")

    @api.depends("employee_id")
    def _compute_user_id(self):
        for wizard in self:
            # sudo: an officer may not read the linked user; only its id is shown
            wizard.user_id = wizard.employee_id.sudo().user_id.id or False

    @api.depends("employee_id")
    def _compute_login(self):
        for wizard in self:
            # sudo: an officer may not read every employee field; the login is shown
            employee = wizard.employee_id.sudo()
            if employee.user_id:
                # sudo: the linked user's login is shown to the employee's officer
                wizard.login = employee.user_id.login or ""
            else:
                wizard.login = tools.email_normalize(employee.work_email) or ""

    def action_grant(self):
        self.ensure_one()
        self.employee_id._hpe_check_officer()
        result = self.employee_id._hpe_grant_portal_access(
            login=self.login,
            send_invitation=self.send_invitation,
        )
        if result["invitation_failed"]:
            message = self.env._(
                "Portal access granted to %(name)s, but the invitation email "
                "could not be sent.",
                name=self.employee_id.name,
            )
        elif result["invited"]:
            message = self.env._(
                "Portal access granted to %(name)s. An invitation email was sent.",
                name=self.employee_id.name,
            )
        else:
            message = self.env._(
                "Portal access granted to %(name)s.",
                name=self.employee_id.name,
            )
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": message,
                "sticky": False,
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }
