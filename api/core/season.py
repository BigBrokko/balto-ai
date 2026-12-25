from datetime import date


def is_christmas(day: date) -> bool:
    return day.month == 12 or (day.month == 1 and day.day == 1)
