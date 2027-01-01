"""Working days and shifts; contracts/methods.md §12.1 of spec 018.

Pure functions. All times are naive UTC; a period is (start, stop).
"""

from datetime import timedelta

# 24:00 of a schedule is read as 23:59:59.999999
TOUCH = timedelta(seconds=60)
DAY = timedelta(days=1)


def merge_periods(periods):
    """The periods in order of time; those that touch or overlap become one."""
    merged = []
    for start, stop in sorted(periods):
        if merged and start - merged[-1][1] <= TOUCH:
            merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
        else:
            merged.append((start, stop))
    return merged


def group_shifts(periods):
    """{day: periods} from (day, start, stop) in order of time.

    A piece that touches the last piece of the day before belongs to the shift of
    that day while both together are shorter than 24 hours (D22).
    """
    shifts = {}
    for day, start, stop in periods:
        last = shifts.get(day - DAY, [])[-1:]
        if last and start - last[0][1] <= TOUCH and stop - last[0][0] < DAY:
            day -= DAY
        shifts[day] = merge_periods([*shifts.get(day, []), (start, stop)])
    return shifts


def cut(periods, absences):
    """The periods without the absences; less than a minute left does not count."""
    left = list(periods)
    for start, stop in absences:
        left = [
            piece
            for period in left
            for piece in (
                (period[0], min(period[1], start)),
                (max(period[0], stop), period[1]),
            )
            if piece[1] - piece[0] >= TOUCH
        ]
    return left


def extend_absences(absences, main, second):
    """The absences for the hours of the second schedule on the same day.

    A request holds the hours of the main schedule: one that covers their start
    (their end) also covers the start (the end) of the second hours (D23).
    """
    extended = []
    for start, stop in absences:
        covers_start = start <= main[0][0] + TOUCH and stop > main[0][0]
        covers_end = stop >= main[-1][1] - TOUCH and start < main[-1][1]
        extended.append(
            (
                min(start, second[0][0]) if covers_start else start,
                max(stop, second[-1][1]) if covers_end else stop,
            )
        )
    return extended


def work_days(check_ins, shifts):
    """The working day of each (check_in, date), given in order of time.

    It is the day of the first shift whose window holds the check-in and that has
    no attendance yet, else of the first one that holds it, else the date (D22).
    """
    days, taken = [], set()
    for check_in, day in check_ins:
        held = [shift["day"] for shift in shifts if holds(shift, check_in)]
        free = [shift_day for shift_day in held if shift_day not in taken]
        taken.update((free or held)[:1])
        days.append((free or held or [day])[0])
    return days


def work_end(day, shifts, early):
    """The end of the work that begins with the shift of a day; None without a shift.

    A duty of 24 hours is two shifts that touch, so the next ones are followed as long
    as they do. `early` is the time that a window opens before the work.
    """
    end = None
    for shift in shifts:
        opens, closes = shift["windows"][0][0], shift["windows"][-1][1]
        if shift["day"] == day:
            end = closes
        elif end and opens + early - end > TOUCH:
            break
        elif end:
            end = closes
    return end


def next_minute(moment):
    """The moment itself when it is a full minute, else the next one."""
    full = moment.replace(second=0, microsecond=0)
    return moment if moment == full else full + timedelta(minutes=1)


def holds(shift, moment):
    """True when a window of the shift holds the moment, both ends included."""
    return any(opens <= moment <= closes for opens, closes in shift["windows"])


def overlaps(shift, start, stop):
    """True when an attendance begins or goes on inside a window of the shift."""
    return holds(shift, start) or any(
        start < opens < (stop or start) for opens, _closes in shift["windows"]
    )
