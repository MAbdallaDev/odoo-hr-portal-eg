# pylint: disable=consider-merging-classes-inherited
"""Guards on native time off methods that answer a portal user.

Odoo's `env.user.employee_id` is a sudo record, so a native method that continues from
it skips the access rights. Internal users keep the native behaviour. What was tried,
and what Odoo refuses by itself: research.md, "Native routes and methods".
"""

from odoo import api, models
from odoo.exceptions import AccessError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    @api.model
    def _hpe_refuse_portal_user(self):
        if not self.env.user._is_internal():
            raise AccessError(
                self.env._("You are not allowed to read the company calendar.")
            )

    @api.model
    def get_public_holidays_data(self, date_start, date_end):
        """Also covers get_special_days_data, which calls this method."""
        self._hpe_refuse_portal_user()
        return super().get_public_holidays_data(date_start, date_end)

    @api.model
    def get_mandatory_days_data(self, date_start, date_end):
        self._hpe_refuse_portal_user()
        return super().get_mandatory_days_data(date_start, date_end)

    def get_mandatory_days(self, start_date, end_date):
        self._hpe_refuse_portal_user()
        return super().get_mandatory_days(start_date, end_date)


class ResUsers(models.Model):
    """A portal user can read users under the same parent contact (G-L1-029).

    Their names stay visible, but not whether they are on time off, nor until when.
    """

    _inherit = "res.users"

    def _has_field_access(self, field, operation):
        if (
            field.name == "leave_date_to"
            and self.env.user._is_portal()
            and not self.env.su
            and self._origin != self.env.user
        ):
            return False
        return super()._has_field_access(field, operation)

    @api.model
    def _get_on_leave_ids(self, partner=False):
        """Used for the status "on leave" of users and of partners."""
        on_leave = super()._get_on_leave_ids(partner=partner)
        user = self.env.user
        if not user._is_portal():
            return on_leave
        own_id = user.partner_id.id if partner else user.id
        return [record_id for record_id in on_leave if record_id == own_id]

    @api.depends_context("uid")
    def _compute_display_name(self):
        """Odoo adds the return date to the name when a list asks for it."""
        reader = self.env.user
        formatted = self.env.context.get("formatted_display_name")
        others = self - reader if formatted and reader._is_portal() else self.browse()
        for user in others:
            user.display_name = user.name
        return super(ResUsers, self - others)._compute_display_name()


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _has_field_access(self, field, operation):
        if (
            field.name == "leave_date_to"
            and self.env.user._is_portal()
            and not self.env.su
            and self._origin != self.env.user.partner_id
        ):
            return False
        return super()._has_field_access(field, operation)
