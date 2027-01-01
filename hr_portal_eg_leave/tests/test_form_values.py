from odoo.tests import tagged

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install")
class TestFormValues(HpeLeaveCommon):
    def _portal(self, employee=None):
        employee = employee or self.employee_a
        return employee.with_user(employee.user_id)

    def _form(self):
        return self._portal()._hpe_leave_form_values()

    def _type(self, leave_type):
        return next(t for t in self._form()["types"] if t["id"] == leave_type.id)

    def test_types_are_offered_types_only(self):
        offered = self._portal()._hpe_offered_leave_types() - self.type_hours
        self.assertEqual([t["id"] for t in self._form()["types"]], offered.ids)

    def test_type_dict_shape(self):
        self.assertEqual(
            self._type(self.type_doc),
            {
                "id": self.type_doc.id,
                "name": "HPE Doc",
                "request_unit": "day",
                "support_document": True,
                "requires_allocation": False,
                "available_text": "",
                "first_day": self.employee_a._hpe_leave_open_from().isoformat(),
            },
        )
        self.assertEqual(self._type(self.type_half)["request_unit"], "half_day")

    def test_authorization_type_absent(self):
        ids = [t["id"] for t in self._form()["types"]]
        self.assertNotIn(self.type_hours.id, ids)
        self.assertNotIn(self.type_hours_other.id, ids)

    def test_available_text_only_for_allocation_types(self):
        texts = {t["id"]: t["available_text"] for t in self._form()["types"]}
        self.assertEqual(texts.pop(self.type_paid.id), "10 days")
        self.assertEqual(set(texts.values()), {""})

    def test_half_day_hours(self):
        self.assertEqual(
            self._form()["half_day_hours"],
            {"am": "08:00 - 12:00", "pm": "13:00 - 17:00"},
        )

    def test_half_day_hours_empty_when_days_differ(self):
        calendar = self.employee_a.resource_calendar_id.copy()
        monday = calendar.attendance_ids.filtered(
            lambda line: line.dayofweek == "0" and line.day_period == "morning"
        )
        monday.hour_from = 9
        self.employee_a.resource_calendar_id = calendar
        self.assertEqual(self._form()["half_day_hours"], {})

    def test_half_day_hours_empty_without_fixed_schedule(self):
        calendar = self.employee_a.resource_calendar_id.copy({"flexible_hours": True})
        for value in (calendar, False):
            with self.subTest(calendar=value and value.name):
                self.employee_a.resource_calendar_id = value
                self.assertEqual(self._form()["half_day_hours"], {})

    def test_first_day_is_an_iso_date(self):
        self.assertEqual(
            self._form()["first_day"],
            self.employee_a._hpe_leave_open_from().isoformat(),
        )

    def test_description_max(self):
        self.assertEqual(self._form()["description_max"], 1000)

    def test_max_upload_mb_is_the_limit_of_the_company(self):
        self.company_a.hpe_max_upload_mb = 3
        self.assertEqual(self._form()["max_upload_mb"], 3)
