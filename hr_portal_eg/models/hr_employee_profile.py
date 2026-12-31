# pylint: disable=consider-merging-classes-inherited
import logging
from base64 import b64encode
from subprocess import SubprocessError

from odoo import models
from odoo.exceptions import AccessError, UserError
from odoo.tools import file_open
from odoo.tools.image import image_data_uri
from odoo.tools.misc import format_amount, format_date, get_lang

from ..tools import profile as hpe_profile
from ..tools.validation import HpeUserError

_logger = logging.getLogger(__name__)

# What wkhtmltopdf can draw: not SVG, whose content may load other files, and not WebP.
HPE_PDF_FONT = "hr_portal_eg/static/fonts/cairo/cairo-%s.ttf"
HPE_PDF_LOGO_TYPES = ("data:image/png;", "data:image/jpg;", "data:image/gif;")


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
            "work_location": version.work_location_id._hpe_local_name(),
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

    def _hpe_contract_sheet_values(self):
        """Return the plain values of the contract sheet, on the page and the PDF."""
        self.ensure_one()
        # sudo: portal users cannot read hr.employee; own name and own company only.
        employee = self.sudo()
        company = employee.company_id
        return {
            "contract": self._hpe_contract_values(),
            "company": company.name or "",
            "company_id": company.id,
            "has_logo": not company.uses_default_logo,
            "initials": hpe_profile.company_initials(company.name),
            "employee": employee._hpe_local_name(),
            "issue_date": format_date(self.env, self._hpe_today()),
        }

    def _hpe_contract_logo(self):
        """Return the logo of the own company as a data address, "" for the initials."""
        self.ensure_one()
        # sudo: portal users cannot read hr.employee; the logo of the own company only.
        company = self.sudo().company_id
        logo = company.logo_web
        if company.uses_default_logo or not logo:
            return ""
        source = image_data_uri(logo if isinstance(logo, bytes) else logo.encode())
        return source if source.startswith(HPE_PDF_LOGO_TYPES) else ""

    def _hpe_contract_fonts(self):
        """Return the Arabic font as (weight, data address): the PDF loads nothing."""
        fonts = []
        for weight, number in (("normal", 500), ("bold", 700)):
            with file_open(HPE_PDF_FONT % number, "rb") as font:
                data = b64encode(font.read()).decode()
            fonts.append((weight, f"data:font/ttf;base64,{data}"))
        return fonts

    def _hpe_contract_document(self):
        """Return the HTML of the contract PDF, "" when there is no contract version.

        The owner is checked here too, not only in the route (project brief, rule 10).
        """
        self.ensure_one()
        if self != self.env["hr.employee"]._hpe_get_portal_employee():
            raise AccessError(self.env._("You can only open your own contract."))
        sheet = self._hpe_contract_sheet_values()
        if not sheet["contract"]["has_version"]:
            return ""
        lang = get_lang(self.env)
        values = {
            "sheet": sheet,
            "logo_src": self._hpe_contract_logo(),
            "html_lang": lang.code.replace("_", "-"),
            "html_dir": lang.direction,
            "fonts": lang.direction == "rtl" and self._hpe_contract_fonts(),
        }
        return self.env["ir.qweb"]._render("hr_portal_eg.report_hpe_contract", values)

    def _hpe_contract_pdf(self):
        """Return the contract of the session employee as a PDF, b"" without a version.

        There is no ir.actions.report record on purpose: Odoo's /report/... routes would
        print it for every login (research D18).
        """
        document = self._hpe_contract_document()
        if not document:
            return b""
        # sudo: portal users cannot read the paper format; the document is ready before.
        engine = self.env["ir.actions.report"].sudo()
        try:
            content = engine._run_wkhtmltopdf(
                [document],
                specific_paperformat_args={
                    "data-report-margin-top": 12,
                    "data-report-margin-bottom": 12,
                    "data-report-header-spacing": 0,
                },
            )
            problem = "" if content.startswith(b"%PDF-") else "no PDF came back"
        except (UserError, OSError, SubprocessError) as error:
            problem = type(error).__name__
        if problem:
            # Only the kind of the error: its text may hold values of the document.
            _logger.warning("The contract PDF could not be created: %s", problem)
            raise HpeUserError(
                self.env._(
                    "The PDF could not be created. "
                    "Please try again later or contact HR."
                )
            )
        return content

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

        second_hours = hours_by_day(calendar._hpe_valid_second_calendar())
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
