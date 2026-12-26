"""Forms of a counted noun: Arabic has other words for 1, 2, 3 to 10 and 11 or more."""


def amount_form(amount: float) -> str:
    """Return the form of "day" or "hour" after this amount.

    One of "half", "one", "two", "few", "many" and "other" (0, whole hundreds, parts of
    a day and negative amounts). English uses the same word for the last four.
    """
    if amount in (0.5, 1, 2):
        return {0.5: "half", 1: "one", 2: "two"}[amount]
    if amount < 0 or amount % 1:
        return "other"
    last_digits = amount % 100
    if 3 <= last_digits <= 10:
        return "few"
    if last_digits >= 11:
        return "many"
    return "other"
