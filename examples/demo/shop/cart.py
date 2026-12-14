"""Cart totals. Money is in cents."""

PRICES = {"tea": 300, "cake": 450}

# TODO: unknown items raise KeyError
def total(items):
    return sum(PRICES[i] for i in items)
