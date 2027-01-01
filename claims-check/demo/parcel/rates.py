"""Parcel prices. Money is in pence and weight is in grams throughout this module."""

BASE_PENCE = 350
FREE_GRAMS = 500
STEP_GRAMS = 250
STEP_PENCE = 40
MAX_GRAMS = 20_000


class TooHeavy(ValueError):
    """Raised for a parcel that weighs more than MAX_GRAMS."""


def weight_charge(grams):
    """Return the extra pence for weight above the first 500 grams.

    Every started step of 250 grams costs 40 pence, so 501 grams costs one full step.
    """
    if grams > MAX_GRAMS:
        raise TooHeavy(f"{grams} g is over the limit of {MAX_GRAMS} g")
    extra = max(0, grams - FREE_GRAMS)
    steps = -(-extra // STEP_GRAMS)
    return steps * STEP_PENCE


def price(grams, express=False):
    """Return the price of one parcel in pence.

    Express doubles the base price and leaves the weight charge unchanged.
    """
    base = BASE_PENCE * 2 if express else BASE_PENCE
    return base + weight_charge(grams)


def basket_price(weights, express=False):
    """Return the total price of several parcels in pence, after the basket discount."""
    total = sum(price(grams, express) for grams in weights)
    # Five parcels or more get ten per cent off, rounded down to a whole penny.
    if len(weights) >= 5:
        total = total * 90 // 100
    return total
