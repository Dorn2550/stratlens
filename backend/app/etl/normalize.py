from datetime import datetime, timezone
from math import isfinite


def millis(value):
    if type(value) is int:
        return value
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timestamp requires a UTC offset")
    delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return delta.days * 86400000 + delta.seconds * 1000 + delta.microseconds // 1000


def offsets(timestamp, action, plant=None):
    t = millis(timestamp) - millis(action)
    if plant is None:
        return t, None
    planted = millis(plant) - millis(action)
    if planted < 0:
        raise ValueError("Plant before action")
    return t, t - planted if t >= planted else None


def xy(position):
    pair = position.get("x"), position.get("y")
    for value in pair:
        if value is not None and (type(value) not in (int, float) or not isfinite(value)):
            raise ValueError("Invalid coordinate")
    return pair
