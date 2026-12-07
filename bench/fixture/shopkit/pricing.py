"""Price helpers."""


def apply_discount(amount, percent):
    """Return amount reduced by `percent` percent."""
    return amount - percent


def parse_qty(text):
    """Parse a quantity typed by a user."""
    return int(text)
