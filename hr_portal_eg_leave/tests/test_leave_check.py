import io
from datetime import timedelta

from werkzeug.datastructures import FileStorage

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon

TYPE = "This time off type is not available."
DATE = "Please enter a valid date."
PERIOD = "The selected period is not valid."


class HpeLeaveCheckMixin:
    def _check(self, values, **kw):
        kw.setdefault("full", False)
        return self._hpe_portal()._hpe_leave_check(values, **kw)

    def _hpe_portal(self):
        return self.employee_a.with_user(self.user_a)

    def assertRefused(self, message, values, **kw):
        with self.assertRaises(HpeUserError) as caught:
            self._check(values, **kw)
        self.assertEqual(str(caught.exception), message)


@tagged("post_install", "-at_install", "hpe_security")
class TestLeaveCheckInput(HpeLeaveCheckMixin, HpeLeaveCommon):
    def _free(self, **extra):
        return self._hpe_values(
            self.type_free, self._hpe_day(0), self._hpe_day(1), **extra
        )

    def _half(self, **extra):
        return {
            "holiday_status_id": str(self.type_half.id),
            "leave_length": "half",
            "half_day_date": self._hpe_day(0).isoformat(),
            "half_day_period": "am",
            **extra,
        }

    def test_valid_request(self):
        type_id, vals = self._check(self._free(name="  Family visit "))[:2]
        self.assertEqual(type_id, self.type_free.id)
        self.assertEqual(
            vals,
            {
                "holiday_status_id": self.type_free.id,
                "request_date_from": self._hpe_day(0),
                "request_date_to": self._hpe_day(1),
                "private_name": "Family visit",
            },
        )

    def test_type_missing_or_not_numeric(self):
        for value in (None, "", "abc", "1; drop", "0", "-5", "99999999999"):
            with self.subTest(value=value):
                self.assertRefused(TYPE, self._free(holiday_status_id=value))

    def test_type_not_offered(self):
        for leave_type in (
            self.type_hidden,
            self.type_other_company,
            self.type_noalloc,
        ):
            with self.subTest(name=leave_type.name):
                self.assertRefused(
                    TYPE, self._free(holiday_status_id=str(leave_type.id))
                )

    def test_authorization_type_refused_in_time_off_form(self):
        for leave_type in (self.type_hours, self.type_hours_other):
            with self.subTest(name=leave_type.name):
                self.assertRefused(
                    TYPE, self._free(holiday_status_id=str(leave_type.id))
                )

    def test_bad_date_format(self):
        for value in ("2026-13-01", "01/02/2026", "", None):
            for key in ("request_date_from", "request_date_to"):
                with self.subTest(value=value, key=key):
                    self.assertRefused(DATE, self._free(**{key: value}))

    def test_end_before_start(self):
        self.assertRefused(
            "The end date must be on or after the start date.",
            self._hpe_values(self.type_free, self._hpe_day(1), self._hpe_day(0)),
        )

    def test_full_day_on_half_day_type(self):
        values = self._hpe_values(self.type_half, self._hpe_day(0), self._hpe_day(1))
        vals = self._check(values)[1]
        self.assertEqual(vals["request_date_from_period"], "am")
        self.assertEqual(vals["request_date_to_period"], "pm")
        self.assertEqual(vals["request_date_to"], self._hpe_day(1))

    def test_half_day(self):
        for period in ("am", "pm"):
            with self.subTest(period=period):
                vals = self._check(self._half(half_day_period=period))[1]
                self.assertEqual(vals["request_date_from"], self._hpe_day(0))
                self.assertEqual(vals["request_date_to"], self._hpe_day(0))
                self.assertEqual(vals["request_date_from_period"], period)
                self.assertEqual(vals["request_date_to_period"], period)
        for period in ("xx", "", None):
            with self.subTest(period=period):
                self.assertRefused(PERIOD, self._half(half_day_period=period))
        self.assertRefused(DATE, self._half(half_day_date="tomorrow"))

    def test_leave_length_invalid(self):
        self.assertRefused(PERIOD, self._free(leave_length="xx"))

    def test_leave_length_absent_is_full(self):
        expected = self._check(self._free(leave_length="full"))[1]
        self.assertEqual(self._check(self._free())[1], expected)
        self.assertEqual(self._check(self._free(leave_length=""))[1], expected)

    def test_half_day_refused_on_day_type(self):
        self.assertRefused(
            "This time off type cannot be taken as a half day.",
            self._half(holiday_status_id=str(self.type_free.id)),
        )

    def test_hours_ignored(self):
        expected = self._check(self._free())[1]
        values = self._free(
            request_hour_from="8",
            request_hour_to="9",
            request_date_from_period="pm",
            request_date_to_period="am",
        )
        self.assertEqual(self._check(values)[1], expected)

    def test_description_too_long(self):
        self._check(self._free(name="x" * 1000))
        self.assertRefused(
            "The description is too long. The maximum is 1000 characters.",
            self._free(name="x" * 1001),
        )

    def test_unknown_keys_ignored(self):
        expected = self._check(self._free())[1]
        values = self._free(
            employee_id=str(self.employee_b.id), state="validate", user_id="1"
        )
        self.assertEqual(self._check(values)[1], expected)

    def test_very_long_range_refused(self):
        """Odoo works out the duration day by day: a far end would block the server."""
        start = self._hpe_day(0)
        for days, accepted in ((1095, True), (1096, False)):
            values = self._hpe_values(
                self.type_free, start, start + timedelta(days=days)
            )
            with self.subTest(days=days):
                if accepted:
                    self._check(values)
                else:
                    self.assertRefused(DATE, values)

    def test_first_day_too_far_away_refused(self):
        """Odoo works out an accrual plan day by day up to the first day."""
        today = self.employee_a._hpe_today()
        for days, accepted in ((366, True), (367, False), (-366, True), (-367, False)):
            day = today + timedelta(days=days)
            for values in (
                # Two more days, so that the request never is only a weekend.
                self._hpe_values(self.type_free, day, day + timedelta(days=3)),
                self._half(half_day_date=day.isoformat()),
            ):
                with self.subTest(days=days, length=values.get("leave_length")):
                    if not accepted:
                        self.assertRefused(DATE, values)
                    elif "leave_length" not in values:
                        self._check(values)
        for text in ("0001-01-01", "9999-12-31"):
            with self.subTest(text=text):
                self.assertRefused(
                    DATE, self._free(request_date_from=text, request_date_to=text)
                )


@tagged("post_install", "-at_install", "hpe_security")
class TestLeaveCheckRules(HpeLeaveCheckMixin, HpeLeaveCommon):
    BALANCE = "You do not have enough balance for this time off type."
    MANDATORY = "These dates include a mandatory working day."
    MISSING = "Please attach a supporting document for this time off type."

    def _check(self, values, **kw):
        kw.setdefault("full", True)
        return super()._check(values, **kw)

    def _values(self, leave_type=None, start=0, end=None, **extra):
        end = start if end is None else end
        return self._hpe_values(
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **extra,
        )

    def _leave(self, start, end, **kw):
        leave_type = kw.pop("leave_type", self.type_free)
        return self._hpe_make_leave(
            self.employee_a, leave_type, self._hpe_day(start), self._hpe_day(end), **kw
        )

    def _upload(self, content=b"%PDF-1.4 test", name="a.pdf"):
        return FileStorage(stream=io.BytesIO(content), filename=name)

    def test_no_working_time(self):
        for full in (True, False):
            self.assertRefused(
                "The selected dates contain no working time.",
                self._values(start=5, end=6),
                full=full,
            )

    def test_overlap_with_pending(self):
        self._leave(0, 1)
        self.assertRefused(
            self._hpe_overlap_text(0, 1, self.type_free), self._values(start=1, end=2)
        )
        self._check(self._values(start=2, end=3))

    def test_overlap_with_approved(self):
        self._leave(0, 1, state="validate")
        self.assertRefused(
            self._hpe_overlap_text(0, 1, self.type_free, "Approved"),
            self._values(start=0),
        )

    def test_no_overlap_with_refused_or_cancelled(self):
        self._leave(0, 0, state="refuse")
        self._leave(1, 1, state="cancel")
        self._check(self._values(start=0, end=1))

    def test_no_overlap_with_other_employee(self):
        self._hpe_make_leave(
            self.employee_b, self.type_free, self._hpe_day(0), self._hpe_day(0)
        )
        self._check(self._values())

    def test_overlap_not_checked_when_full_false(self):
        self._leave(0, 1)
        self._check(self._values(start=0, end=1), full=False)

    def test_balance_enough(self):
        self._check(self._values(self.type_paid, 0, 11))

    def test_balance_not_enough(self):
        self.assertRefused(self.BALANCE, self._values(self.type_paid, 0, 14))
        self._check(self._values(self.type_paid, 0, 14), full=False)

    def test_balance_counts_pending(self):
        self._leave(0, 9, leave_type=self.type_paid)
        self.assertRefused(self.BALANCE, self._values(self.type_paid, 14, 16))
        self._check(self._values(self.type_paid, 14, 15))

    def test_balance_on_the_day_of_the_leave(self):
        """An allocation that ends before the leave does not cover it."""
        ending = self._hpe_new_type("HPE Ending", requires_allocation=True)
        self._hpe_allocate(self.employee_a, ending, 5).date_to = self._hpe_day(1)
        self._check(self._values(ending, 0, 1))
        self.assertRefused(self.BALANCE, self._values(ending, 7, 8))

    def _two_periods(self, first, second, overlap=0, **vals):
        """A type with an allocation until Sunday of week 1 and one from the Monday."""
        leave_type = self._hpe_new_type("HPE Periods", requires_allocation=True, **vals)
        for days, dates in (
            (first, {"date_to": self._hpe_day(6 + overlap)}),
            (second, {"date_from": self._hpe_day(7)}),
        ):
            if days:
                self._hpe_allocate(self.employee_a, leave_type, days, **dates)
        return leave_type

    def _odoo_accepts(self, leave_type, start, end):
        """Create the leave as HR would, and undo it."""
        try:
            with self.env.cr.savepoint() as savepoint:
                self._leave(start, end, leave_type=leave_type)
                savepoint.rollback()
        except ValidationError:
            return False
        finally:
            self.env.invalidate_all()
        return True

    def test_balance_over_two_allocations(self):
        """A request over the change of year uses the balance of both years."""
        leave_type = self._two_periods(2, 5)
        self._check(self._values(leave_type, 3, 11))  # 2 days, then 5
        self.assertRefused(self.BALANCE, self._values(leave_type, 2, 9))
        self.assertRefused(self.BALANCE, self._values(leave_type, 3, 14))

    def test_balance_is_the_one_of_odoo(self):
        """The check refuses exactly what Odoo itself refuses at create."""
        capped = {"allows_negative": True, "max_allowed_negative": 2}
        setups = (
            ((2, 5), []),
            ((2, 0), []),
            ((0, 5), []),
            ((2, 5), [(7, 9)]),
            # The first allocation ends in the second period: a later leave took it.
            ((5, 5, 7), [(7, 11)]),
            ((5, 5, 7), [(7, 11), (14, 15)]),
            ((5, 5, 7), [(0, 3)]),
            # Nothing is left for that later leave when an earlier one takes it.
            ((5, 0, 7), [(7, 11)]),
            ((2, 5), [], capped),
            ((2, 5), [(7, 10)], capped),
            ((5, 0, 7), [(7, 11)], capped),
            ((0, 5), [], capped),
        )
        requests = (
            (1, 1),
            (3, 4),
            (2, 4),
            (3, 8),
            (3, 11),
            (3, 14),
            (16, 17),
            (16, 22),
        )
        answers = set()
        for number, (periods, leaves, *extra) in enumerate(setups):
            leave_type = self._two_periods(*periods, **(extra[0] if extra else {}))
            for start, end in leaves:
                self._leave(start, end, leave_type=leave_type)
            for start, end in requests:
                if any(start <= last and first <= end for first, last in leaves):
                    continue
                with self.subTest(setup=number, start=start, end=end):
                    accepted = self._odoo_accepts(leave_type, start, end)
                    answers.add(accepted)
                    new_leave = self._check(
                        self._values(self.type_free, start, end), full=False
                    )[2]
                    new_leave.holiday_status_id = leave_type
                    self.assertIs(
                        self._hpe_portal()._hpe_leave_has_balance(new_leave), accepted
                    )
            self.env["hr.leave"].search(
                [("holiday_status_id", "=", leave_type.id)]
            ).unlink()
        self.assertEqual(answers, {True, False})

    def test_balance_negative_cap(self):
        capped = self._hpe_new_type(
            "HPE Capped",
            requires_allocation=True,
            allows_negative=True,
            max_allowed_negative=2,
        )
        self._hpe_allocate(self.employee_a, capped, 10)
        self._check(self._values(capped, 0, 15))  # 12 working days
        self.assertRefused(self.BALANCE, self._values(capped, 0, 16))

    def _mandatory_day(self, company):
        self.env["hr.leave.mandatory.day"].create(
            {
                "name": "HPE Stocktaking",
                "start_date": self._hpe_day(1),
                "end_date": self._hpe_day(1),
                "company_id": company.id,
            }
        )

    def test_mandatory_day(self):
        self._mandatory_day(self.company_a)
        self.assertRefused(self.MANDATORY, self._values(start=0, end=2))
        self._check(self._values(start=2))

    def test_mandatory_day_other_company_ignored(self):
        self._mandatory_day(self.company_b)
        self._check(self._values(start=0, end=2))

    def test_document_required_missing(self):
        self.assertRefused(self.MISSING, self._values(self.type_doc))

    def test_document_valid_pdf_accepted(self):
        document = self._check(self._values(self.type_doc), upload=self._upload())[3]
        self.assertEqual(document, ("a.pdf", "application/pdf", b"%PDF-1.4 test"))

    def test_optional_document_checked_for_every_type(self):
        self.company_a.hpe_max_upload_mb = 1
        cases = (
            (
                b"%PDF-1.4" + b"0" * 1024 * 1024,
                "The file is too large. The maximum size is 1 MB.",
            ),
            (
                b"MZ\x90\x00 not a document",
                "This file type is not allowed. Allowed types: PDF, JPEG, PNG, WEBP.",
            ),
        )
        for leave_type in (self.type_doc, self.type_free):
            for content, message in cases:
                with self.subTest(name=leave_type.name, message=message):
                    self.assertRefused(
                        message,
                        self._values(leave_type),
                        upload=self._upload(content),
                    )
        self.assertIsNone(self._check(self._values(self.type_free))[3])

    def test_order_of_checks(self):
        self._leave(0, 0)
        self.assertRefused(
            self._hpe_overlap_text(0, 0, self.type_free),
            self._values(self.type_paid, 0, 14),
        )

    def test_returns_transient_record(self):
        before = self.env["hr.leave"].sudo().search_count([])
        new_leave = self._check(self._values(start=0, end=1))[2]
        self.assertFalse(new_leave.id)
        self.assertEqual(new_leave.employee_id.id, self.employee_a.id)
        self.assertEqual(new_leave.number_of_days, 2)
        self.env.flush_all()
        self.assertEqual(self.env["hr.leave"].sudo().search_count([]), before)
