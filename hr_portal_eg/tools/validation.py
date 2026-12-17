"""Turn raw request values into safe Python values.

Every function raises ``HpeUserError`` with a fixed, translatable message, which is
safe to show to the user. Nothing from the input is echoed in a message.
"""

# These are plain functions with no env, so self.env._ is not available.
# pylint: disable=prefer-env-translation

import math
import re
from datetime import date, datetime

import pytz

from odoo.exceptions import UserError
from odoo.tools.mimetypes import guess_mimetype
from odoo.tools.translate import LazyTranslate

_lt = LazyTranslate(__name__)


class HpeUserError(UserError):
    """An error whose text is ours: fixed, translated and safe to show to an employee.

    Odoo raises plain ``UserError`` and ``ValidationError`` too, and their text may name
    other employees, so the portal shows the text of this class only.
    """


HPE_ALLOWED_MIMES = ("application/pdf", "image/jpeg", "image/png", "image/webp")
HPE_DEFAULT_MAX_BYTES = 10 * 1024 * 1024
HPE_MAX_FILENAME = 100

_INVALID_NUMBER = _lt("Please enter a valid number.")
_INVALID_DATE = _lt("Please enter a valid date.")

_FLOAT_RE = re.compile(r"[+-]?(\d+([.,]\d*)?|[.,]\d+)")
_INT_RE = re.compile(r"[+-]?\d+")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_DATETIME_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}")
# C0 and C1 control characters, except tab and line feed.
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def _text(value):
    """Return the stripped string, or "" for anything that is not a string."""
    return value.strip() if isinstance(value, str) else ""


def _check_range(number, minimum, maximum):
    too_small = minimum is not None and number < minimum
    too_big = maximum is not None and number > maximum
    if not (too_small or too_big):
        return number
    if minimum is None or maximum is None:
        raise HpeUserError(_INVALID_NUMBER)
    raise HpeUserError(
        _lt(
            "Please enter a number between %(min)s and %(max)s.",
            min=minimum,
            max=maximum,
        )
    )


def parse_float(value, minimum=None, maximum=None):
    """Return a finite float. Both "," and "." are decimal separators."""
    text = _text(value)
    if not _FLOAT_RE.fullmatch(text):
        raise HpeUserError(_INVALID_NUMBER)
    number = float(text.replace(",", "."))
    # A very long run of digits overflows to infinity.
    if not math.isfinite(number):
        raise HpeUserError(_INVALID_NUMBER)
    return _check_range(number, minimum, maximum)


def parse_int(value, minimum=None, maximum=None):
    """Return a whole number; "1.5" is invalid."""
    text = _text(value)
    if not _INT_RE.fullmatch(text):
        raise HpeUserError(_INVALID_NUMBER)
    try:
        number = int(text)
    except ValueError:
        # Python refuses to convert thousands of digits.
        raise HpeUserError(_INVALID_NUMBER) from None
    return _check_range(number, minimum, maximum)


def parse_date(value):
    """Return a date from "YYYY-MM-DD"."""
    text = _text(value)
    if not _DATE_RE.fullmatch(text):
        raise HpeUserError(_INVALID_DATE)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise HpeUserError(_INVALID_DATE) from None


def parse_datetime_local(value, tz_name):
    """Return naive UTC from "YYYY-MM-DDTHH:MM" written in the timezone tz_name."""
    text = _text(value)
    if not _DATETIME_RE.fullmatch(text):
        raise HpeUserError(_INVALID_DATE)
    timezone = pytz.timezone(tz_name or "UTC")
    try:
        local = timezone.localize(datetime.fromisoformat(text))
        return local.astimezone(pytz.utc).replace(tzinfo=None)
    except (ValueError, OverflowError):
        raise HpeUserError(_INVALID_DATE) from None


def clean_text(value, max_len, required=False):
    """Return the text without control characters, with "\\n" line endings."""
    text = value if isinstance(value, str) else ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_RE.sub("", text).strip()
    if len(text) > max_len:
        raise HpeUserError(
            _lt("The text is too long. The maximum is %(max)s characters.", max=max_len)
        )
    if required and not text:
        raise HpeUserError(_lt("This field is required."))
    return text


def _safe_filename(filename):
    """Keep the last path part only, without control characters."""
    name = re.split(r"[/\\]", filename)[-1]
    name = _CONTROL_RE.sub("", name).replace("\n", "").replace("\t", "").strip()
    if name in ("", ".", ".."):
        name = "file"
    return name[:HPE_MAX_FILENAME]


def validate_upload(
    file_storage,
    max_bytes=HPE_DEFAULT_MAX_BYTES,
    allowed_mimetypes=HPE_ALLOWED_MIMES,
):
    """Return (filename, mimetype, content) for an uploaded file.

    The type is detected from the content; the name and the type sent by the
    browser are never trusted.
    """
    if not file_storage or not file_storage.filename:
        raise HpeUserError(_lt("The file is empty."))
    # One byte more than allowed is enough to know it is too large.
    content = file_storage.read(max_bytes + 1)
    if not content:
        raise HpeUserError(_lt("The file is empty."))
    if len(content) > max_bytes:
        raise HpeUserError(
            _lt(
                "The file is too large. The maximum size is %(max_mb)s MB.",
                max_mb=f"{max_bytes / 1024 / 1024:g}",
            )
        )
    mimetype = guess_mimetype(content)
    if mimetype not in allowed_mimetypes:
        raise HpeUserError(
            _lt("This file type is not allowed. Allowed types: PDF, JPEG, PNG, WEBP.")
        )
    return _safe_filename(file_storage.filename), mimetype, content
