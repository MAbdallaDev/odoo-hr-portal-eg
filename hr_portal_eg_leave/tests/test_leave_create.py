import io

from werkzeug.datastructures import FileStorage

from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon


class HpeLeaveCreateMixin:
    def _create(self, values, **kw):
        leave_id = self.employee_a.with_user(self.user_a)._hpe_leave_create(
            values, **kw
        )
        self.assertIs(type(leave_id), int)
        return self.env["hr.leave"].sudo().browse(leave_id)

    def _values(self, leave_type=None, start=0, end=1, **extra):
        return self._hpe_values(
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **extra,
        )

    def _upload(self, name="proof.pdf"):
        return FileStorage(stream=io.BytesIO(b"%PDF-1.4 test"), filename=name)

    def _leaves(self):
        return (
            self.env["hr.leave"]
            .sudo()
            .search([("employee_id", "in", (self.employee_a | self.employee_b).ids)])
        )

    def _attachments(self, leave):
        return (
            self.env["ir.attachment"]
            .sudo()
            .search([("res_model", "=", "hr.leave"), ("res_id", "in", leave.ids)])
        )


@tagged("post_install", "-at_install", "hpe_security")
class TestLeaveCreate(HpeLeaveCreateMixin, HpeLeaveCommon):
    def test_creates_confirm_leave_for_session_employee(self):
        leave = self._create(self._values())
        self.assertEqual(leave.employee_id, self.employee_a)
        self.assertEqual(leave.state, "confirm")
        self.assertEqual(leave.holiday_status_id, self.type_free)
        self.assertEqual(leave.request_date_from, self._hpe_day(0))
        self.assertEqual(leave.request_date_to, self._hpe_day(1))
        self.assertEqual(leave.number_of_days, 2.0)
        self.assertEqual(leave.create_uid, self.user_a)

    def test_employee_id_in_values_is_ignored(self):
        leave = self._create(self._values(employee_id=self.employee_b.id))
        self.assertEqual(leave.employee_id, self.employee_a)
        self.assertEqual(self._leaves(), leave)

    def test_state_in_values_is_ignored(self):
        leave = self._create(self._values(state="validate", number_of_days="0.1"))
        self.assertEqual((leave.state, leave.number_of_days), ("confirm", 2.0))

    def test_description_stored(self):
        leave = self._create(self._values(name="Family <b>visit</b>"))
        self.assertEqual(leave.private_name, "Family <b>visit</b>")

    def test_half_day_leave_created(self):
        leave = self._create(
            {
                "holiday_status_id": str(self.type_half.id),
                "leave_length": "half",
                "half_day_date": self._hpe_day(0).isoformat(),
                "half_day_period": "pm",
            }
        )
        self.assertEqual(leave.request_date_from_period, "pm")
        self.assertEqual(leave.request_date_to_period, "pm")
        self.assertEqual(leave.number_of_days, 0.5)

    def test_attachment_linked_server_side(self):
        leave = self._create(self._values(self.type_doc), upload=self._upload())
        [attachment] = self._attachments(leave)
        self.assertEqual(attachment.name, "proof.pdf")
        self.assertEqual(attachment.mimetype, "application/pdf")
        self.assertEqual(attachment.raw, b"%PDF-1.4 test")
        self.assertFalse(attachment.public)
        self.assertEqual(attachment.create_uid, self.user_a)

    def test_attachment_name_is_basename(self):
        leave = self._create(
            self._values(), upload=self._upload("../../etc/passwd.pdf")
        )
        self.assertEqual(self._attachments(leave).name, "passwd.pdf")

    def test_optional_attachment_linked(self):
        leave = self._create(self._values(self.type_free), upload=self._upload())
        self.assertEqual(len(self._attachments(leave)), 1)

    def test_no_attachment_without_upload(self):
        self.assertFalse(self._attachments(self._create(self._values())))

    def test_approver_activity_created(self):
        self.employee_a.leave_manager_id = self.user_manager
        leave = self._create(self._values(self.type_paid))
        self.assertEqual(leave.activity_ids.user_id, self.user_manager)

    def test_no_validation_type_is_auto_approved(self):
        self.assertEqual(self._create(self._values(self.type_auto)).state, "validate")

    def test_check_failure_creates_nothing(self):
        for values, upload in (
            (self._values(self.type_hidden), None),
            (self._values(self.type_doc), None),
            (self._values(start=5, end=6), None),
            (self._values(self.type_paid, 0, 14), None),
        ):
            with self.assertRaises(HpeUserError):
                self._create(values, upload=upload)
        self.assertFalse(self._leaves())
