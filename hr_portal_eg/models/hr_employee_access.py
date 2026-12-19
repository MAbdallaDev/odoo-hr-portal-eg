# Spec 002 keeps its hr.employee methods in this separate file (plan.md).
# pylint: disable=consider-merging-classes-inherited
import logging

from odoo import Command, api, fields, models, tools
from odoo.exceptions import AccessError, UserError, ValidationError

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hpe_portal_state = fields.Selection(
        [
            ("not_granted", "Not Granted"),
            ("active", "Active"),
            ("broken", "Needs Attention"),
        ],
        string="Portal Access",
        compute="_compute_hpe_portal_state",
        groups="hr.group_hr_user",
    )

    @api.depends(
        "hpe_portal_enabled",
        "active",
        "user_id",
        "user_id.active",
        "user_id.all_group_ids",
    )
    def _compute_hpe_portal_state(self):
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        for employee in self:
            # sudo: an HR user may not read every user's groups; the result is only
            # a selection key
            user = employee.user_id.sudo()
            if not employee.hpe_portal_enabled or not employee.active:
                employee.hpe_portal_state = "not_granted"
            elif user and user.active and group in user.all_group_ids:
                employee.hpe_portal_state = "active"
            else:
                employee.hpe_portal_state = "broken"

    @api.constrains("hpe_portal_enabled", "user_id")
    def _check_hpe_portal_user(self):
        for employee in self:
            if employee.hpe_portal_enabled and not employee.user_id:
                raise ValidationError(
                    self.env._(
                        "An employee with portal access must have a linked user. "
                        "Revoke the portal access first."
                    )
                )

    def write(self, vals):
        flagged = self.browse()
        if vals.get("active") is False:
            flagged = self.filtered("hpe_portal_enabled")
        res = super().write(vals)
        if flagged:
            # sudo: archiving may be done by an HR user without the officer
            # group; the revoke core runs as superuser with the archive note
            flagged.with_context(
                hpe_auto_revoke=True
            ).sudo()._hpe_revoke_portal_access()
        return res

    def _hpe_max_upload_bytes(self):
        self.ensure_one()
        # sudo: portal users cannot read the company; only one integer is read
        value = self.sudo().company_id.hpe_max_upload_mb
        return (value or 10) * 1024 * 1024

    def _hpe_check_officer(self):
        if not self.env.user.has_group("hr_portal_eg.group_hpe_officer"):
            raise AccessError(
                self.env._("Only HR officers can grant or revoke portal access.")
            )

    def action_hpe_grant_portal_access(self):
        self.ensure_one()
        self._hpe_check_officer()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Grant Portal Access"),
            "res_model": "hr.portal.access.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_employee_id": self.id},
        }

    def action_hpe_revoke_portal_access(self):
        self._hpe_check_officer()
        self._hpe_revoke_portal_access()
        name = self[:1].name or ""
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._(
                    "Portal access revoked for %(name)s.",
                    name=name,
                ),
                "sticky": False,
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def _hpe_revoke_portal_access(self):
        auto_revoke = bool(self.env.su and self.env.context.get("hpe_auto_revoke"))
        if not auto_revoke:
            self._hpe_check_officer()
            self.check_access("write")

        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        for employee in self:
            # sudo: an officer may not read every user; only membership is
            # checked here
            user = employee.user_id.sudo()
            has_flag = employee.hpe_portal_enabled
            has_group = bool(user and group in user.all_group_ids)
            if not has_flag and not has_group:
                continue

            if has_flag:
                # sudo: the field is read-only for the form; only this flag is
                # written
                employee.sudo().write({"hpe_portal_enabled": False})

            if user:
                # sudo: count only, across companies
                others = (
                    self.env["hr.employee"]
                    .sudo()
                    .with_context(active_test=False)
                    .search_count(
                        [
                            ("user_id", "=", user.id),
                            ("hpe_portal_enabled", "=", True),
                            ("id", "!=", employee.id),
                        ]
                    )
                )
                if not others and has_group:
                    # sudo: removing one fixed group needs system rights
                    user.sudo().write({"group_ids": [Command.unlink(group.id)]})

            if auto_revoke:
                body = self.env._(
                    "Portal access revoked because the employee was archived."
                )
            else:
                body = self.env._(
                    "Portal access revoked by %(user)s.",
                    user=self.env.user.name,
                )
            employee.message_post(body=body, subtype_xmlid="mail.mt_note")

    def _hpe_grant_portal_access(self, login=None, send_invitation=True):
        self.ensure_one()
        self._hpe_check_officer()
        self.check_access("write")

        if not self.active:
            raise UserError(self.env._("Archived employees cannot get portal access."))

        # sudo: an officer may not read every user's state and company; only
        # these checks use the values
        user = self.user_id.sudo()
        if user and not user.active:
            raise UserError(
                self.env._(
                    "The user linked to this employee is archived. "
                    "Ask an administrator to restore it first."
                )
            )
        if user and user.company_id != self.company_id:
            raise UserError(
                self.env._(
                    "The main company of the user must be the company of the employee."
                )
            )

        created = False
        if not user:
            email = tools.email_normalize(login or self.work_email)
            if not email:
                raise UserError(
                    self.env._("Please enter a valid email address as the login.")
                )

            # sudo: check for an existing user by login, email or partner;
            # nothing is returned to the caller
            existing = (
                self.env["res.users"]
                .sudo()
                .with_context(active_test=False)
                .search(
                    [
                        "|",
                        "|",
                        ("login", "=", email),
                        ("email", "=", email),
                        ("partner_id", "=", self.work_contact_id.id or False),
                    ],
                    limit=1,
                )
            )
            if existing:
                raise UserError(
                    self.env._(
                        "A user with this email already exists but is not linked "
                        "to this employee. Ask an administrator to link it on the "
                        "Settings tab of the employee."
                    )
                )

            if not self.work_contact_id:
                # sudo: the officer may lack contact creation rights; one work
                # contact for this employee
                self.sudo()._create_work_contacts()
                self.invalidate_recordset(["work_contact_id"])
            contact = self.work_contact_id
            if not contact.email:
                # sudo: only the normalised email is written on the employee's
                # own work contact
                contact.sudo().write({"email": email})

            # sudo: the officer has no create right on users; all values are
            # built here except the normalised email
            user = (
                self.env["res.users"]
                .sudo()
                .with_context(no_reset_password=True)
                ._create_user_from_template(
                    {
                        "login": email,
                        "email": email,
                        "partner_id": contact.id,
                        "company_id": self.company_id.id,
                        "company_ids": [Command.set([self.company_id.id])],
                    }
                )
            )
            if not user._is_portal():
                raise UserError(
                    self.env._(
                        "The portal user could not be created. "
                        "Please contact an administrator."
                    )
                )
            # sudo: user_id is a restricted employee field
            self.sudo().write({"user_id": user.id})
            created = True

        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        changed = False
        if group not in user.all_group_ids:
            # sudo: adding one fixed group to the linked user needs system
            # rights
            user.sudo().write({"group_ids": [Command.link(group.id)]})
            changed = True

        if not self.hpe_portal_enabled:
            # sudo: the field is read-only for the form; only this flag is
            # written
            self.sudo().write({"hpe_portal_enabled": True})
            changed = True

        if changed:
            self.message_post(
                body=self.env._(
                    "Portal access granted by %(user)s.",
                    user=self.env.user.name,
                ),
                subtype_xmlid="mail.mt_note",
            )

        invited = False
        invitation_failed = False
        if send_invitation and (created or user.state == "new"):
            try:
                # sudo: same reason as user creation; reset-password needs user
                # rights
                user.sudo().with_context(create_user=True).action_reset_password()
                invited = True
            except UserError:
                _logger.info("portal invitation not sent for employee %s", self.id)
                invitation_failed = True

        return {
            "created": created,
            "invited": invited,
            "invitation_failed": invitation_failed,
        }
