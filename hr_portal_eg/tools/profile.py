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


def company_initials(name: str | None) -> str:
    """Return the first letter or digit of the first two words that have one."""
    firsts = (
        next((char for char in word if char.isalnum()), "")
        for word in (name or "").split()
    )
    return "".join([first for first in firsts if first][:2]).upper()
