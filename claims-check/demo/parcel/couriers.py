"""Choosing a courier for a parcel."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Courier:
    """One courier. A lower rank is preferred when two couriers take the same number of days."""

    name: str
    days: int
    rank: int
    max_grams: int


def able(couriers, grams):
    """Return the couriers that accept this weight, in the order they were given."""
    # A courier's limit is inclusive: a parcel of exactly max_grams is accepted.
    return [c for c in couriers if grams <= c.max_grams]


def choose(couriers, grams):
    """Return the fastest courier that accepts the weight.

    When no courier accepts it, the result is None and no error is raised.
    """
    options = able(couriers, grams)
    if not options:
        return None
    return min(options, key=lambda c: (c.days, c.rank))


def names(couriers):
    """Return the courier names in alphabetical order, each name once.

    The list passed in is not changed.
    """
    return sorted({c.name for c in couriers})
