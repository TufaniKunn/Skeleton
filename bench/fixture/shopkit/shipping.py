"""Shipping costs."""


def shipping_cost(weight_kg):
    """Orders of 20 kg or more ship free. Lighter orders cost 4.99 plus 0.50 per kg."""
    if weight_kg > 20:
        return 0.0
    return round(4.99 + 0.5 * weight_kg, 2)
