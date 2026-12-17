from decimal import Decimal, ROUND_HALF_EVEN


def cents(amount):
    return int(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) * 100)
