"""Fixtures shared by the profile, contract and department tests of spec 003."""

from datetime import date, timedelta

from odoo import Command

from .common import HpeHttpCommon, HpeTestCommon
from .common_access import HpeAccessMixin

HPE_MARKERS = {
    # Other people (data-model 6.1)
    "employee_b_name": "HPE Marker Bea",
    "employee_b_email": "b.marker@example.test",
    "employee_c_name": "HPE Marker Cyd",
    "manager_email": "mgr.marker@example.test",
    "manager_work_phone": "MARK-MGRPHONE-01",
    "manager_mobile_phone": "MARK-MGRMOBILE-02",
    "manager_private_phone": "MARK-MGRPRIV-03",
    "colleague_email": "col.marker@example.test",
    "colleague_work_phone": "MARK-COLPHONE-04",
    "colleague_private_phone": "MARK-COLPRIV-05",
    "employee_d_name": "HPE Marker Dan",
    # Other versions of employee A (data-model 6.2)
    "old_job_title": "MARK-OLDTITLE-06",
    "old_department": "HPE Marker Old Dept",
    "old_work_location": "HPE Marker Old Loc",
    "future_job_title": "MARK-FUTURETITLE-07",
    # Sensitive fields of employee A (data-model 6.3)
    "identification_id": "MARK-ID-10",
    "ssnid": "MARK-SSN-11",
    "passport_id": "MARK-PASS-12",
    "permit_no": "MARK-PERMIT-13",
    "visa_no": "MARK-VISA-14",
    "place_of_birth": "MARK-BIRTHPLACE-15",
    "spouse_complete_name": "MARK-SPOUSE-16",
    "legal_name": "MARK-LEGAL-17",
    "private_street": "MARK-STREET-18",
    "private_street2": "MARK-STREET2-19",
    "private_city": "MARK-CITY-20",
    "private_zip": "MARK-ZIP-21",
    "private_phone": "MARK-PHONE-22",
    "private_email": "mark-private-23@example.test",
    "private_car_plate": "MARK-PLATE-24",
    "emergency_contact": "MARK-EMERG-25",
    "emergency_phone": "MARK-EPHONE-26",
    "bank_account": "MARK-IBAN-27",
    "barcode": "MARK-BADGE-28",
    "pin": "290029",
    "study_field": "MARK-FIELD-30",
    "study_school": "MARK-SCHOOL-31",
    "additional_note": "MARK-NOTE-32",
    "category_tag": "MARK-TAG-33",
    "department_note": "MARK-DEPTNOTE-34",
    "chatter_message": "MARK-CHATTER-35",
    "hr_responsible_name": "hpe_officer (hr_portal_eg.group_hpe_officer)",
}

HPE_DATE_MARKERS = {
    "manager_birthday": date(1971, 2, 3),
    "passport_expiration_date": date(2033, 3, 9),
    "visa_expire": date(2032, 2, 8),
    "work_permit_expiration_date": date(2034, 4, 10),
    "birthday": date(1987, 6, 23),
    "spouse_birthdate": date(1988, 7, 24),
}


class HpeProfileMixin(HpeAccessMixin):
    HPE_MARKERS = HPE_MARKERS
    HPE_DATE_MARKERS = HPE_DATE_MARKERS

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_profile_setup()

    @classmethod
    def _hpe_profile_setup(cls):
        if cls.__dict__.get("_hpe_profile_ready"):
            return
        cls._hpe_setup_base()
        env = cls.env
        company_a = cls.company_a
        markers = cls.HPE_MARKERS
        dates = cls.HPE_DATE_MARKERS

        cls.dept_sales = env["hr.department"].create(
            {
                "name": "HPE Sales",
                "company_id": company_a.id,
                "note": markers["department_note"],
            }
        )
        cls.dept_other = env["hr.department"].create(
            {"name": "HPE Other Dept", "company_id": company_a.id}
        )
        cls.dept_old = env["hr.department"].create(
            {"name": markers["old_department"], "company_id": company_a.id}
        )
        cls.job_sales = env["hr.job"].create(
            {
                "name": "HPE Sales Rep",
                "company_id": company_a.id,
                "department_id": cls.dept_sales.id,
            }
        )
        cls.location = env["hr.work.location"].create(
            {
                "name": "HPE Cairo HQ",
                "company_id": company_a.id,
                "address_id": company_a.partner_id.id,
                "location_type": "office",
            }
        )
        cls.location_old = env["hr.work.location"].create(
            {
                "name": markers["old_work_location"],
                "company_id": company_a.id,
                "address_id": company_a.partner_id.id,
                "location_type": "office",
            }
        )
        attendance_lines = []
        for dayofweek in ("6", "0", "1", "2", "3"):
            for day_period, hour_from, hour_to in (
                ("morning", 8.0, 12.0),
                ("afternoon", 13.0, 17.0),
            ):
                attendance_lines.append(
                    Command.create(
                        {
                            "name": f"{dayofweek} {day_period}",
                            "dayofweek": dayofweek,
                            "hour_from": hour_from,
                            "hour_to": hour_to,
                            "day_period": day_period,
                        }
                    )
                )
        cls.calendar = env["resource.calendar"].create(
            {
                "name": "HPE 40h",
                "company_id": company_a.id,
                "tz": "Africa/Cairo",
                "attendance_ids": attendance_lines,
            }
        )

        cls.manager = env["hr.employee"].create(
            {"name": "HPE Manager Mia", "company_id": company_a.id}
        )
        cls.manager.write(
            {
                "work_email": markers["manager_email"],
                "work_phone": markers["manager_work_phone"],
                "mobile_phone": markers["manager_mobile_phone"],
                "private_phone": markers["manager_private_phone"],
                "birthday": dates["manager_birthday"],
            }
        )
        cls.colleague = env["hr.employee"].create(
            {"name": "HPE Colleague Col", "company_id": company_a.id}
        )
        cls.colleague.write(
            {
                "department_id": cls.dept_sales.id,
                "job_title": "Account Manager",
                "work_email": markers["colleague_email"],
                "work_phone": markers["colleague_work_phone"],
                "private_phone": markers["colleague_private_phone"],
            }
        )
        cls.employee_d = env["hr.employee"].create(
            {
                "name": markers["employee_d_name"],
                "company_id": company_a.id,
                "department_id": cls.dept_other.id,
            }
        )
        cls.dept_sales.manager_id = cls.manager
        cls.employee_b.write(
            {
                "name": markers["employee_b_name"],
                "department_id": cls.dept_other.id,
                "work_email": markers["employee_b_email"],
            }
        )
        cls.employee_c.write({"name": markers["employee_c_name"]})

        today = cls.employee_a._hpe_today()
        cls.today = today
        cls.contract_type = env.ref("hr.contract_type_permanent")
        egypt = env.ref("base.eg")
        cls.employee_a.write(
            {
                "department_id": cls.dept_sales.id,
                "job_id": cls.job_sales.id,
                "job_title": "HPE Sales Rep",
                "parent_id": cls.manager.id,
                "work_location_id": cls.location.id,
                "resource_calendar_id": cls.calendar.id,
                "contract_type_id": cls.contract_type.id,
                "contract_date_start": today - timedelta(days=400),
                "contract_date_end": False,
                "trial_date_end": today - timedelta(days=300),
                "wage": 5233.0,
                "work_email": "emp.a@example.test",
                "work_phone": "+20 100 000 0001",
                "mobile_phone": "+20 100 000 0002",
                "hr_responsible_id": cls.user_officer.id,
                "identification_id": markers["identification_id"],
                "ssnid": markers["ssnid"],
                "passport_id": markers["passport_id"],
                "permit_no": markers["permit_no"],
                "visa_no": markers["visa_no"],
                "passport_expiration_date": dates["passport_expiration_date"],
                "visa_expire": dates["visa_expire"],
                "work_permit_expiration_date": dates["work_permit_expiration_date"],
                "birthday": dates["birthday"],
                "place_of_birth": markers["place_of_birth"],
                "country_of_birth": egypt.id,
                "country_id": egypt.id,
                "sex": "female",
                "marital": "married",
                "spouse_complete_name": markers["spouse_complete_name"],
                "spouse_birthdate": dates["spouse_birthdate"],
                "children": 2,
                "legal_name": markers["legal_name"],
                "private_street": markers["private_street"],
                "private_street2": markers["private_street2"],
                "private_city": markers["private_city"],
                "private_zip": markers["private_zip"],
                "private_state_id": env.ref("base.state_eg_c").id,
                "private_country_id": egypt.id,
                "private_phone": markers["private_phone"],
                "private_email": markers["private_email"],
                "private_car_plate": markers["private_car_plate"],
                "distance_home_work": 8731,
                "km_home_work": 8731,
                "emergency_contact": markers["emergency_contact"],
                "emergency_phone": markers["emergency_phone"],
                "barcode": markers["barcode"],
                "pin": markers["pin"],
                "certificate": "bachelor",
                "study_field": markers["study_field"],
                "study_school": markers["study_school"],
                "additional_note": markers["additional_note"],
            }
        )
        cls.partner_bank = env["res.partner.bank"].create(
            {
                "acc_number": markers["bank_account"],
                "partner_id": cls.employee_a.work_contact_id.id,
            }
        )
        category = env["hr.employee.category"].create({"name": markers["category_tag"]})
        cls.employee_a.write(
            {
                "bank_account_ids": [Command.set([cls.partner_bank.id])],
                "category_ids": [Command.set([category.id])],
            }
        )
        cls.employee_a.message_post(body=markers["chatter_message"])

        cls.old_version = cls.employee_a.create_version(
            {
                "date_version": today - timedelta(days=730),
                "job_title": markers["old_job_title"],
                "department_id": cls.dept_old.id,
                "work_location_id": cls.location_old.id,
                "wage": 7311.0,
                "contract_date_start": False,
                "contract_date_end": False,
            }
        )
        cls.current_version = cls.employee_a.current_version_id
        cls.future_version = cls.employee_a.create_version(
            {
                "date_version": today + timedelta(days=60),
                "job_title": markers["future_job_title"],
                "wage": 9477.0,
            }
        )
        cls._hpe_profile_ready = True

    def _hpe_set_show_wage(self, company, value):
        company.sudo().hpe_show_wage = value

    def _hpe_get_page(self, path, login="hpe_emp_a", headers=None):
        self._hpe_login(login)
        return self.url_open(path, allow_redirects=False, headers=headers)


class HpeProfileCommon(HpeProfileMixin, HpeTestCommon):
    pass


class HpeProfileHttpCommon(HpeProfileMixin, HpeHttpCommon):
    pass
