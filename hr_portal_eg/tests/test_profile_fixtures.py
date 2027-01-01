from odoo.tests import tagged

from .common_profile import HpeProfileCommon


@tagged("post_install", "-at_install")
class TestProfileFixtures(HpeProfileCommon):
    def test_three_versions(self):
        versions = self.employee_a.version_ids
        self.assertEqual(len(versions), 3)
        self.assertEqual(
            set((self.old_version, self.current_version, self.future_version)),
            set(versions),
        )
        self.assertNotEqual(self.old_version, self.current_version)
        self.assertNotEqual(self.current_version, self.future_version)
        self.assertLess(
            self.old_version.date_version, self.current_version.date_version
        )
        self.assertLess(
            self.current_version.date_version, self.future_version.date_version
        )

    def test_current_version_is_middle(self):
        self.assertEqual(self.employee_a.current_version_id, self.current_version)
        self.assertEqual(self.current_version.job_title, "HPE Sales Rep")
        self.assertEqual(self.current_version.department_id, self.dept_sales)
        self.assertEqual(self.old_version.job_title, self.HPE_MARKERS["old_job_title"])
        self.assertEqual(
            self.future_version.job_title, self.HPE_MARKERS["future_job_title"]
        )

    def test_markers_stored(self):
        markers = self.HPE_MARKERS
        dates = self.HPE_DATE_MARKERS
        employee = self.employee_a.sudo()
        version = self.current_version.sudo()

        # Other people
        self.assertEqual(self.employee_b.sudo().name, markers["employee_b_name"])
        self.assertEqual(self.employee_b.sudo().work_email, markers["employee_b_email"])
        self.assertEqual(self.employee_c.sudo().name, markers["employee_c_name"])
        self.assertEqual(self.employee_d.sudo().name, markers["employee_d_name"])
        self.assertEqual(self.manager.sudo().work_email, markers["manager_email"])
        self.assertEqual(self.manager.sudo().work_phone, markers["manager_work_phone"])
        self.assertEqual(
            self.manager.sudo().mobile_phone, markers["manager_mobile_phone"]
        )
        self.assertEqual(
            self.manager.sudo().private_phone, markers["manager_private_phone"]
        )
        self.assertEqual(self.manager.sudo().birthday, dates["manager_birthday"])
        self.assertEqual(self.colleague.sudo().work_email, markers["colleague_email"])
        self.assertEqual(
            self.colleague.sudo().work_phone, markers["colleague_work_phone"]
        )
        self.assertEqual(
            self.colleague.sudo().private_phone, markers["colleague_private_phone"]
        )

        # Other versions
        self.assertEqual(self.old_version.sudo().job_title, markers["old_job_title"])
        self.assertEqual(self.old_version.sudo().wage, 7311.0)
        self.assertEqual(
            self.old_version.sudo().department_id.name, markers["old_department"]
        )
        self.assertEqual(
            self.old_version.sudo().work_location_id.name,
            markers["old_work_location"],
        )
        self.assertEqual(
            self.future_version.sudo().job_title, markers["future_job_title"]
        )
        self.assertEqual(self.future_version.sudo().wage, 9477.0)

        # Employee A: identity, personal, private, emergency, bank and HR fields
        self.assertEqual(employee.identification_id, markers["identification_id"])
        self.assertEqual(employee.ssnid, markers["ssnid"])
        self.assertEqual(employee.passport_id, markers["passport_id"])
        self.assertEqual(employee.permit_no, markers["permit_no"])
        self.assertEqual(employee.visa_no, markers["visa_no"])
        self.assertEqual(
            employee.passport_expiration_date, dates["passport_expiration_date"]
        )
        self.assertEqual(employee.visa_expire, dates["visa_expire"])
        self.assertEqual(
            employee.work_permit_expiration_date,
            dates["work_permit_expiration_date"],
        )
        self.assertEqual(employee.birthday, dates["birthday"])
        self.assertEqual(employee.place_of_birth, markers["place_of_birth"])
        self.assertEqual(employee.spouse_complete_name, markers["spouse_complete_name"])
        self.assertEqual(employee.spouse_birthdate, dates["spouse_birthdate"])
        self.assertEqual(employee.legal_name, markers["legal_name"])
        self.assertEqual(employee.private_street, markers["private_street"])
        self.assertEqual(employee.private_street2, markers["private_street2"])
        self.assertEqual(employee.private_city, markers["private_city"])
        self.assertEqual(employee.private_zip, markers["private_zip"])
        self.assertEqual(employee.private_phone, markers["private_phone"])
        self.assertEqual(employee.private_email, markers["private_email"])
        self.assertEqual(employee.private_car_plate, markers["private_car_plate"])
        self.assertEqual(employee.distance_home_work, 8731)
        self.assertEqual(employee.km_home_work, 8731)
        self.assertEqual(employee.emergency_contact, markers["emergency_contact"])
        self.assertEqual(employee.emergency_phone, markers["emergency_phone"])
        self.assertEqual(employee.barcode, markers["barcode"])
        self.assertEqual(employee.pin, markers["pin"])
        self.assertEqual(employee.study_field, markers["study_field"])
        self.assertEqual(employee.study_school, markers["study_school"])
        self.assertEqual(employee.additional_note, markers["additional_note"])
        self.assertEqual(version.wage, 5233.0)
        self.assertEqual(employee.work_email, "emp.a@example.test")
        self.assertEqual(employee.work_phone, "+20 100 000 0001")
        self.assertEqual(employee.mobile_phone, "+20 100 000 0002")
        self.assertEqual(employee.hr_responsible_id, self.user_officer)
        self.assertEqual(
            employee.hr_responsible_id.name, markers["hr_responsible_name"]
        )
        self.assertIn(
            markers["bank_account"], employee.bank_account_ids.mapped("acc_number")
        )
        self.assertIn(markers["category_tag"], employee.category_ids.mapped("name"))
        self.assertEqual(self.dept_sales.sudo().note, markers["department_note"])
        self.assertTrue(
            any(
                markers["chatter_message"] in (message.body or "")
                for message in employee.message_ids
            )
        )

    def test_other_employees_exist(self):
        self.assertEqual(self.dept_sales.name, "HPE Sales")
        self.assertEqual(self.dept_sales.manager_id, self.manager)
        self.assertEqual(self.job_sales.name, "HPE Sales Rep")
        self.assertEqual(self.location.name, "HPE Cairo HQ")
        self.assertEqual(self.calendar.name, "HPE 40h")
        self.assertEqual(self.calendar.hours_per_week, 40.0)
        self.assertEqual(len(self.calendar.attendance_ids), 10)
        self.assertEqual(self.contract_type.name, "Permanent")
        self.assertTrue(self.partner_bank.exists())
        self.assertTrue(self.manager.exists())
        self.assertTrue(self.colleague.exists())
        self.assertTrue(self.employee_d.exists())
        self.assertEqual(self.dept_old.name, self.HPE_MARKERS["old_department"])
