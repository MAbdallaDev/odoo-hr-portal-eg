from odoo import api, models
from odoo.exceptions import AccessError

HPE_PORTAL_PROTECTED_USER_FIELDS = frozenset(
    {
        "additional_note",
        "barcode",
        "category_ids",
        "display_name",
        "email",
        "emergency_contact",
        "emergency_phone",
        "employee_bank_account_ids",
        "friday_location_id",
        "image_1920",
        "job_title",
        "km_home_work",
        "mobile_phone",
        "monday_location_id",
        "name",
        "phone",
        "pin",
        "private_city",
        "private_country_id",
        "private_email",
        "private_phone",
        "private_state_id",
        "private_street",
        "private_street2",
        "private_zip",
        "saturday_location_id",
        "sunday_location_id",
        "thursday_location_id",
        "tuesday_location_id",
        "tz",
        "visa_expire",
        "wednesday_location_id",
        "work_email",
        "work_location_id",
        "work_phone",
    }
)


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.model
    def _self_accessible_fields(self):
        readable, writeable = super()._self_accessible_fields()
        if self.env.user.share:
            readable = frozenset(
                name
                for name in readable
                if not (name in self._fields and self._fields[name].groups)
            )
        return readable, writeable

    def write(self, vals):
        if (
            not self.env.su
            and self.env.user._is_portal()
            and HPE_PORTAL_PROTECTED_USER_FIELDS & set(vals)
        ):
            raise AccessError(
                self.env._(
                    "You are not allowed to change these details yourself. "
                    "Please contact HR."
                )
            )
        return super().write(vals)
