"""Old helpers kept from v1."""
import math

from shopkit.inventory import get_stok_level


def old_tax_calc(amount):
    return math.floor(amount * 1.07)


def low_stock(name):
    return get_stok_level(name) < 3
