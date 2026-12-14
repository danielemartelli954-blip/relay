from .cart import total

# DECISION: receipts are plain text, so they print anywhere
def receipt(items):
    return f"TOTAL {total(items) / 100:.2f}"
