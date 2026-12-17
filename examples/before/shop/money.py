from decimal import Decimal, ROUND_HALF_UP


def cents(amount):
    return int(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)
