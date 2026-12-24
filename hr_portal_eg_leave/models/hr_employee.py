from odoo import models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_offered_leave_types(self):
        """Return the types this employee may request, as a sudo recordset.

        Internal: callers reduce the result to plain values.
        """
        self.ensure_one()
        # sudo: no ACL on hr.leave.type for the employee; the domain is bound to the
        # employee's company and the employee is fixed in the context
        employee = self.sudo()
        company = employee.company_id
        leave_types = (
            employee.env["hr.leave.type"]
            .with_context(employee_id=employee.id, default_employee_id=employee.id)
            .search(
                [
                    ("active", "=", True),
                    ("hpe_portal_available", "=", True),
                    "|",
                    ("company_id", "=", company.id),
                    "&",
                    ("company_id", "=", False),
                    ("country_id", "in", [False, company.country_id.id]),
                ],
                order="sequence, id",
            )
        )
        # The native cache of this field does not know which employee it was made for.
        leave_types.invalidate_recordset(["has_valid_allocation"], flush=False)
        return leave_types.filtered(
            lambda leave_type: (
                not leave_type.requires_allocation or leave_type.has_valid_allocation
            )
            and (
                leave_type.request_unit != "hour"
                or leave_type == company.hpe_authorization_type_id
            )
        )
