"""rules/activity.py - the activity log, grouped by day.   [OWNER: Zhi Hui]

No Flask and no database here, just Python.
"""
from datetime import date, timedelta          # built-in: dates, day maths


def activity_by_day(rows, today):
    """Groups the log for the page. `rows` = {'action', 'created_at'}, newest first (the order is kept).
    Returns [{'label': 'Today' / 'Yesterday' / '21 December 2026', 'rows': [{'time', 'action'}, ...]}, ...]."""
    names = {today: 'Today', today - timedelta(days=1): 'Yesterday'}
    days = {}                                        # a dict keeps the order its keys were added in
    for row in rows:
        day_text, time_text = row['created_at'].split(' ')        # '2026-12-29 14:32'
        day = date.fromisoformat(day_text)
        label = names.get(day, f"{day.day} {day.strftime('%B %Y')}")
        days.setdefault(label, []).append({'time': time_text, 'action': row['action']})
    return [{'label': label, 'rows': entries} for label, entries in days.items()]
