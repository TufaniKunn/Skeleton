"""Stock tracking."""

_STOCK = {"apple": 10, "pear": 0, "plum": 4}


def get_stok_level(name):
    return _STOCK.get(name, 0)


def in_stock(name):
    return get_stok_level(name) > 0


def restock(name, qty):
    _STOCK[name] = get_stok_level(name) + qty
    return _STOCK[name]
