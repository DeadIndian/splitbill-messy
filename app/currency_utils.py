import re

from app.exceptions import BadInput

_AMOUNT = re.compile(r"(0|[1-9][0-9]{0,9})\.[0-9]{2}")
MAX_AMOUNT = 1_000_000_000  # ₹100 crore: far above any bill, and still exact to the paisa.


def parse_amount(value):
    """Return a request amount unchanged if it is a positive two-decimal rupee string."""
    if isinstance(value, str) and _AMOUNT.fullmatch(value) and 0 < float(value) <= MAX_AMOUNT:
        return value
    raise BadInput("amount")


def to_float(value):
    if isinstance(value, str):
        value = value.strip().replace("Rs", "").replace("₹", "")
    return float(value)


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    # Sometimes a string, sometimes a float. Callers guess.
    if isinstance(value, str):
        return f"{round_rupees(value):.2f}"
    return round(value, 2)
