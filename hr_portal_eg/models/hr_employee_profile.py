# pylint: disable=consider-merging-classes-inherited
from odoo import models
from odoo.tools.image import image_data_uri
from odoo.tools.misc import format_amount, format_date, get_lang

from ..tools import profile as hpe_profile


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_service_tiles(self):
        tiles = super()._hpe_service_tiles()
        tiles.extend(
            [
                {
                    "key": "contract",
                    "sequence": 10,
                    "title": self.env._("My Contract"),
                    "url": "/my/ess/contract",
                    "icon": "fa-file-text-o",
                    "badge": False,
                },
                {
                    "key": "department",
                    "sequence": 20,
                    "title": self.env._("My Department"),
                    "url": "/my/ess/department",
                    "icon": "fa-sitemap",
                    "badge": False,
                },
                {
                    "key": "profile",
                    "sequence": 30,
                    "title": self.env._("My Profile"),
                    "url": "/my/ess/profile",
                    "icon": "fa-user",
                    "badge": False,
                },
            ]
        )
        return tiles

    def _hpe_profile_values(self):
        """Return the plain strings of the My Profile page."""
        self.ensure_one()
        # sudo: portal users cannot read hr.employee; self is the session employee.
        employee = self.sudo()
        version = employee.current_version_id
        raw = employee.avatar_128
        avatar = ""
        if raw:
            avatar = image_data_uri(raw if isinstance(raw, bytes) else raw.encode())
        return {
            "name": employee._hpe_local_name(),
            "avatar": avatar,
            "job_title": employee._hpe_job_title_text(),
            "company": employee.company_id.name or "",
            "department": (version.department_id.name or "" if version else ""),
            "work_email": employee.work_email or "",
            "work_phone": employee.work_phone or "",
            "mobile_phone": employee.mobile_phone or "",
        }

    def _hpe_empty_contract_values(self):
        """Return the empty contract shape when the employee has no version."""
        return {
            "has_version": False,
            "job_title": "",
            "department": "",
            "manager": "",
            "work_location": "",
            "schedule_name": "",
            "schedule_hours_per_week": "",
            "schedule_flexible": False,
            "schedule_rows": [],
            "contract_type": "",
            "contract_status": "none",
            "contract_status_label": self.env._("No contract recorded"),
            "contract_start": "",
            "contract_end": "",
            "trial_end": "",
        }

    def _hpe_contract_values(self):
        """Return the plain strings of the My Contract page."""
        self.ensure_one()
        # sudo: contract fields need the HR manager group; self is the session employee.
        employee = self.sudo()
        version = employee.current_version_id
        if not version or version.employee_id != employee:
            return self._hpe_empty_contract_values()
        calendar = version.resource_calendar_id
        start = version.contract_date_start
        end = version.contract_date_end
        trial = version.trial_date_end
        status = hpe_profile.contract_status(self._hpe_today(), start, end)
        status_labels = {
            "none": self.env._("No contract recorded"),
            "upcoming": self.env._("Not started yet"),
            "active": self.env._("Active"),
            "ended": self.env._("Ended"),
        }
        values = {
            "has_version": True,
            "job_title": employee._hpe_job_title_text(),
            "department": version.department_id.name or "",
            "manager": employee.parent_id._hpe_local_name(),
            "work_location": version.work_location_id._hpe_local_name(),
            "schedule_name": calendar.name or "",
            "schedule_hours_per_week": hpe_profile.format_hours(
                calendar.hours_per_week
            ),
            "schedule_flexible": bool(
                calendar.flexible_hours or calendar.schedule_type == "flexible"
            ),
            "schedule_rows": self._hpe_schedule_rows(calendar),
            "contract_type": version.contract_type_id.name or "",
            "contract_status": status,
            "contract_status_label": status_labels[status],
            "contract_start": format_date(self.env, start) if start else "",
            "contract_end": format_date(self.env, end) if end else "",
            "trial_end": format_date(self.env, trial) if trial else "",
        }
        if employee.company_id.hpe_show_wage:
            wage = version["wage"]
            if wage > 0:
                values["wage"] = format_amount(self.env, wage, version.currency_id)
        return values

    def _hpe_department_values(self):
        """Return the plain strings and rows of the My Department page."""
        self.ensure_one()
        # sudo: portal users cannot read department members; self is the employee.
        employee = self.sudo()
        department = employee.current_version_id.department_id
        if not department:
            return {
                "department": "",
                "manager": "",
                "members": [],
                "total": 0,
                "truncated": False,
            }
        domain = [
            ("current_version_id.department_id", "=", department.id),
            ("company_id", "=", employee.company_id.id),
        ]
        # sudo: same reason; only names and job titles are returned.
        Employee = self.env["hr.employee"].sudo()
        total = Employee.search_count(domain)
        members = Employee.search(
            domain,
            order="name, id",
            limit=hpe_profile.HPE_DEPARTMENT_MEMBERS_LIMIT,
        )
        rows = []
        for member in members:
            rows.append(
                {
                    "name": member._hpe_local_name(),
                    "job_title": member._hpe_job_title_text(),
                    "is_me": member == employee,
                }
            )
        return {
            "department": department.name or "",
            "manager": department.manager_id._hpe_local_name(),
            "members": rows,
            "total": total,
            "truncated": total > len(members),
        }

    def _hpe_schedule_rows(self, calendar):
        """Return one plain row per working day of the main schedule."""
        if not calendar:
            return []
        if (
            calendar.flexible_hours
            or calendar.schedule_type == "flexible"
            or calendar.two_weeks_calendar
        ):
            return []

        def hours_by_day(source):
            lines = source.attendance_ids.filtered(
                lambda line: not line.display_type and line.day_period != "lunch"
            )
            by_day = {}
            for line in lines:
                by_day.setdefault(line.dayofweek, []).append(line)
            result = {}
            for dayofweek, day_lines in by_day.items():
                periods = []
                for line in sorted(
                    day_lines, key=lambda item: (item.hour_from, item.hour_to)
                ):
                    if periods and line.hour_from <= periods[-1][1]:
                        periods[-1][1] = max(periods[-1][1], line.hour_to)
                    else:
                        periods.append([line.hour_from, line.hour_to])
                result[dayofweek] = ", ".join(
                    f"{hpe_profile.float_to_hhmm(hour_from)} - "
                    f"{hpe_profile.float_to_hhmm(hour_to)}"
                    for hour_from, hour_to in periods
                )
            return result

        second = calendar.hpe_second_calendar_id
        if (
            not second
            or not second.active
            or second.flexible_hours
            or second.schedule_type == "flexible"
            or second.two_weeks_calendar
        ):
            second_hours = {}
        else:
            second_hours = hours_by_day(second)
        main_hours = hours_by_day(calendar)
        labels = dict(
            self.env["resource.calendar.attendance"]
            ._fields["dayofweek"]
            ._description_selection(self.env)
        )
        week_start = get_lang(self.env).week_start
        rows = []
        for dayofweek in sorted(
            main_hours, key=lambda day: hpe_profile.day_position(day, week_start)
        ):
            rows.append(
                {
                    "day": labels[dayofweek],
                    "hours": main_hours[dayofweek],
                    "second_hours": second_hours.get(dayofweek, ""),
                }
            )
        return rows
