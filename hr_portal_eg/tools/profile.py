"""Pure helpers for the employee profile, job and contract summary."""

from __future__ import annotations

from datetime import date

HPE_DEPARTMENT_MEMBERS_LIMIT = 100


def contract_status(today: date, start: date | False, end: date | False) -> str:
    """Return ``none``, ``upcoming``, ``ended`` or ``active``."""
    if not start:
        return "none"
    if start > today:
        return "upcoming"
    if end and end < today:
        return "ended"
    return "active"


def float_to_hhmm(value: float) -> str:
    """Format a day fraction as HH:MM, clamped to 00:00 - 24:00."""
    if not value:
        return "00:00"
    clamped = min(max(value, 0), 24)
    minutes = round(clamped * 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}"


def format_hours(value: float) -> str:
    """Format weekly hours without trailing zeros; empty for zero or None."""
    if not value or value <= 0:
        return ""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def day_position(dayofweek: str, week_start: str) -> int:
    """Return the place of a day in the week.

    `dayofweek` is "0" (Monday) to "6", `week_start` is "1" (Monday) to "7", as in Odoo.
    """
    return (int(dayofweek) - int(week_start) + 1) % 7


def company_initials(name: str | None) -> str:
    """Return the first letter or digit of the first two words that have one."""
    firsts = (
        next((char for char in word if char.isalnum()), "")
        for word in (name or "").split()
    )
    return "".join([first for first in firsts if first][:2]).upper()


def local_name(lang: str | None, name: str | None, name_ar: str | None) -> str:
    """Return the Arabic name on an Arabic page, when there is one; else the name."""
    arabic = (name_ar or "").strip()
    if arabic and (lang or "").startswith("ar"):
        return arabic
    return name or ""


def job_title_text(job_name: str | None, job_title: str | None, is_custom: bool) -> str:
    """Return the job, which Odoo translates, unless HR wrote a custom title."""
    if job_name and not (is_custom and job_title):
        return job_name
    return job_title or ""
