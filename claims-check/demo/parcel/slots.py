"""Delivery slots, held in memory for one day."""

FIRST_HOUR = 8
LAST_HOUR = 18
PER_SLOT = 3


class Slots:
    """Counts bookings for each hour of the day."""

    def __init__(self):
        self.booked = {}

    def free(self, hour):
        """Return how many bookings this hour can still take.

        An hour outside opening times has 0 places and is not an error.
        """
        if not FIRST_HOUR <= hour < LAST_HOUR:
            return 0
        return PER_SLOT - self.booked.get(hour, 0)

    def book(self, hour):
        """Book one place and return True, or return False when the hour is full or closed."""
        if self.free(hour) == 0:
            return False
        self.booked[hour] = self.booked.get(hour, 0) + 1
        return True

    def cancel(self, hour):
        """Give one place back.

        Raises KeyError when the hour holds no booking.
        """
        if not self.booked.get(hour):
            raise KeyError(hour)
        self.booked[hour] -= 1

    def next_free(self, after):
        """Return the first hour later than `after` with a free place, or None when the day is full."""
        # The search starts at the hour after `after`, so `after` itself is never returned.
        for hour in range(max(after + 1, FIRST_HOUR), LAST_HOUR):
            if self.free(hour):
                return hour
        return None
