import json

from odoo.http import request, route

from .portal import HrPortal


class HrPortalAccountGuard(HrPortal):
    def _hpe_user_has_employee(self):
        # sudo: a bool only; active employees (default active_test)
        employee_model = request.env["hr.employee"].sudo()
        return bool(
            employee_model.search_count([("user_id", "=", request.env.user.id)])
        )

    def _hpe_partner_is_employee_contact(self, partner):
        # sudo: a bool only
        return bool(partner) and bool(partner.sudo().employee_ids)

    def _hpe_changes_contact_vat(self, vat):
        """Odoo copies the Tax ID of a new address to an empty one on its parent."""
        # Odoo stores str(value), so a file part (false without a name) counts too.
        vat = "" if vat is None else str(vat).strip()
        contact = request.env.user.partner_id.commercial_partner_id
        return (
            bool(vat)
            and vat != (contact.vat or "").strip()
            and self._hpe_user_has_employee()
        )

    def _hpe_contact_managed_refusal(self):
        return json.dumps(
            {
                "invalid_fields": [],
                "messages": [self._hpe_contact_managed_message()],
            }
        )

    def _hpe_contact_managed_message(self):
        return request.env._(
            "Your contact details are managed by HR. Please contact HR to change them."
        )

    def _hpe_notice_messages(self):
        messages = super()._hpe_notice_messages()
        messages.update(
            {
                "contact_managed": self._hpe_contact_managed_message(),
                "account_managed": request.env._(
                    "Your account is linked to your employee record, so it cannot be "
                    "deleted here. Please contact HR."
                ),
            }
        )
        return messages

    @route()
    def account(self, **kwargs):
        partner = request.env.user.partner_id
        if self._hpe_partner_is_employee_contact(partner):
            employee = request.env["hr.employee"]._hpe_get_portal_employee()
            return self._hpe_redirect(
                "/my/ess/profile" if employee else "/my",
                notice="contact_managed",
            )
        return super().account(**kwargs)

    @route()
    def portal_address_submit(self, partner_id=None, **form_data):
        if self._hpe_changes_contact_vat(form_data.get("vat")):
            return self._hpe_contact_managed_refusal()
        try:
            pid = int(partner_id)
        except (TypeError, ValueError):
            return super().portal_address_submit(partner_id=partner_id, **form_data)
        partner = request.env["res.partner"].browse(pid).exists()
        if self._hpe_partner_is_employee_contact(partner):
            return self._hpe_contact_managed_refusal()
        return super().portal_address_submit(partner_id=partner_id, **form_data)

    @route()
    def deactivate_account(self, validation, password, **post):
        if self._hpe_user_has_employee():
            return self._hpe_redirect("/my", notice="account_managed")
        return super().deactivate_account(validation, password, **post)
