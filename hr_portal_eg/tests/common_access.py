"""Fixtures shared by the access tests of spec 002."""

from .common import HpeHttpCommon, HpeTestCommon


class HpeAccessMixin:
    @classmethod
    def _hpe_access_setup(cls):
        if cls.__dict__.get("_hpe_access_ready"):
            return
        cls.officer_b = cls._hpe_new_user(
            "hpe_officer_b",
            "base.group_user,hr_portal_eg.group_hpe_officer",
            cls.company_b,
        )
        cls.user_noof = cls._hpe_new_user("hpe_noof", "hr.group_hr_user")
        cls._hpe_access_ready = True

    @classmethod
    def _hpe_make_employee(cls, name, email, company=None, **vals):
        company = company or cls.company_a
        partner = cls.env["res.partner"].create({"name": name, "email": email or False})
        employee_vals = {
            "name": name,
            "company_id": company.id,
            "work_contact_id": partner.id,
            "hpe_portal_enabled": False,
        }
        employee_vals.update(vals)
        return cls.env["hr.employee"].create(employee_vals)

    def _hpe_grant(self, officer, employee, **kw):
        return employee.with_user(officer)._hpe_grant_portal_access(**kw)


class HpeAccessCommon(HpeAccessMixin, HpeTestCommon):
    pass


class HpeAccessHttpCommon(HpeAccessMixin, HpeHttpCommon):
    pass
