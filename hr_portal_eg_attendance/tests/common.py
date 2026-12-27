"""Fixtures shared by the attendance tests of spec 004.

Tests never use demo data and never rely on the real clock except through ``age_s``.
"""

import time
from datetime import datetime

import pytz
from freezegun import freeze_time

from odoo import Command

from odoo.addons.hr_portal_eg.tests.common import HpeHttpCommon, HpeTestCommon

CAIRO = (30.0712, 31.0175)
ALEXANDRIA = (31.2001, 29.9187)
RIYADH = (24.7136, 46.6753)
CAIRO_TZ = "Africa/Cairo"
WORK_DAYS = ("6", "0", "1", "2", "3")
# Sunday to Thursday, 22:00 to 06:00
NIGHT_LINES = [(day, 22, 24) for day in WORK_DAYS] + [
    (day, 0, 6) for day in ("0", "1", "2", "3", "4")
]


class HpeAttendanceMixin:
    @classmethod
    def _hpe_attendance_setup(cls):
        cls._hpe_setup_base()
        location = cls.env["hr.work.location"]
        address_a = cls.company_a.partner_id
        cls.loc_cairo = location.create(
            {
                "name": "Cairo HQ Test",
                "location_type": "office",
                "company_id": cls.company_a.id,
                "address_id": address_a.id,
                "hpe_latitude": CAIRO[0],
                "hpe_longitude": CAIRO[1],
                "hpe_radius_m": 150,
                "hpe_max_accuracy_m": 50,
            }
        )
        cls.loc_alex = location.create(
            {
                "name": "Alexandria Test",
                "location_type": "office",
                "company_id": cls.company_a.id,
                "address_id": address_a.id,
                "hpe_latitude": ALEXANDRIA[0],
                "hpe_longitude": ALEXANDRIA[1],
                "hpe_radius_m": 200,
                "hpe_max_accuracy_m": 50,
            }
        )
        cls.loc_home = location.create(
            {
                "name": "Home Test",
                "location_type": "home",
                "company_id": cls.company_a.id,
                "address_id": address_a.id,
                "hpe_geofence_enabled": False,
            }
        )
        cls.loc_riyadh = location.create(
            {
                "name": "Riyadh Test",
                "location_type": "office",
                "company_id": cls.company_b.id,
                "address_id": cls.company_b.partner_id.id,
                "hpe_latitude": RIYADH[0],
                "hpe_longitude": RIYADH[1],
                "hpe_radius_m": 150,
                "hpe_max_accuracy_m": 50,
            }
        )
        cls.employee_a.work_location_id = cls.loc_cairo
        cls.employee_b.work_location_id = cls.loc_alex
        cls.employee_c.work_location_id = cls.loc_riyadh
        # No time limit: these tests use the real clock, also at night and on Fridays
        for employee in cls.employee_a | cls.employee_b | cls.employee_c:
            employee.resource_calendar_id = cls._hpe_schedule(
                [],
                name="HPE Test Flexible",
                schedule_type="flexible",
                company_id=employee.company_id.id,
                tz=employee.resource_calendar_id.tz,
            )

    @classmethod
    def _hpe_schedule(cls, lines, **values):
        """A fixed schedule from lines of (dayofweek, hour from, hour to)."""
        return cls.env["resource.calendar"].create(
            {
                "name": "HPE Test Schedule",
                "company_id": cls.company_a.id,
                "tz": CAIRO_TZ,
                "attendance_ids": [
                    Command.create(
                        {
                            "name": f"{day} {hour_from:g}-{hour_to:g}",
                            "dayofweek": day,
                            "hour_from": hour_from,
                            "hour_to": hour_to,
                            "day_period": "morning" if hour_from < 12 else "afternoon",
                        }
                    )
                    for day, hour_from, hour_to in lines
                ],
                **values,
            }
        )

    @staticmethod
    def _hpe_offset_lat(lat, metres):
        """Latitude ``metres`` north of ``lat`` (one degree is about 111194.9 m)."""
        return lat + metres / 111194.9

    def _hpe_check(
        self,
        employee,
        action="check_in",
        lat=None,
        lon=None,
        accuracy=10,
        age_s=1,
        **extra,
    ):
        lat = CAIRO[0] if lat is None else lat
        lon = CAIRO[1] if lon is None else lon
        position_ts = extra.pop("position_ts", int(time.time() * 1000) - age_s * 1000)
        return employee._hpe_attendance_check(
            action,
            lat,
            lon,
            accuracy,
            position_ts,
            extra.pop("ip_address", "10.0.0.1"),
            extra.pop("browser", "chrome"),
        )


class HpeAttendanceCommon(HpeAttendanceMixin, HpeTestCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_attendance_setup()


class HpeAttendanceHttpCommon(HpeAttendanceMixin, HpeHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_attendance_setup()


class HpeShiftCommon(HpeAttendanceCommon):
    """Work from Sunday to Thursday, 08:00 to 16:00 in Cairo, for the employees of
    company A. The tests freeze the clock; the reference day is Wednesday
    16 December 2026."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.schedule = cls._hpe_schedule(
            [(day, *hours) for day in WORK_DAYS for hours in ((8, 12), (12, 16))]
        )
        (cls.employee_a | cls.employee_b).resource_calendar_id = cls.schedule

    @staticmethod
    def _hpe_at(local_text, tz=CAIRO_TZ):
        """The naive UTC time of a local time such as "2026-12-16 08:00"."""
        text = local_text if local_text.count(":") == 2 else f"{local_text}:00"
        local = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
        return (
            pytz.timezone(tz).localize(local).astimezone(pytz.utc).replace(tzinfo=None)
        )

    def _hpe_check_at(self, local_text, action="check_in", employee=None, **values):
        """The button at a local time, with a position of that moment."""
        with freeze_time(self._hpe_at(local_text)):
            return self._hpe_check(employee or self.employee_a, action, **values)

    def _hpe_attendances(self, employee=None):
        return self.env["hr.attendance"].search(
            [("employee_id", "=", (employee or self.employee_a).id)], order="check_in"
        )
