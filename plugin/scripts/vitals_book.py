"""Where the counted numbers are put together (module vitals): the value of each vital sign, how it went day by day, and what it is
made of. What cannot be known is never put in, so it is never taken for 0."""
import statistics
import time

DAY = 86400
RECENT = 28


def day(t):
    return time.strftime("%Y-%m-%d", time.localtime(t))


def last_days(n):
    """The last n days, today the last of them."""
    noon = time.mktime((*time.localtime()[:3], 12, 0, 0, 0, 0, -1))
    return [day(noon - DAY * i) for i in range(n - 1, -1, -1)]


def middle(numbers):
    """The middle one; None when there is none."""
    numbers = [n for n in numbers if n is not None]
    return statistics.median(numbers) if numbers else None


def most(counts, n=10):
    """[[name, how many]], the most first."""
    return [[k, v] for k, v in sorted(counts.items(), key=lambda x: (-x[1], str(x[0])))[:n]]


class Book:
    """now: {id: value}; days: {id: {day: number}}; of: {id: [task ids it counts]}; each: {id: {task: its own number}}."""

    def __init__(self):
        self.now, self.days, self.of, self.each = {}, {}, {}, {}

    def put(self, i, value, days=None, of=None):
        if value is None:
            return
        self.now[i] = round(value, 4) if isinstance(value, float) else value
        if days:
            self.days[i] = {d: round(n, 4) if isinstance(n, float) else n for d, n in sorted(days.items())}
        if of is not None:
            self.of[i] = sorted(of)

    def tasks(self, i, ids, when=None):
        """A number that counts tasks: which ones, and the day of each ({task: seconds})."""
        days = {}
        for t in ids:
            if when and when.get(t):
                days[day(when[t])] = days.get(day(when[t]), 0) + 1
        self.put(i, len(ids), days, ids)

    def recent(self, i, n=RECENT):
        """The sum of the last n days of a number already put in."""
        return sum(self.days.get(i, {}).get(d, 0) for d in last_days(n))
