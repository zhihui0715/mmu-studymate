"""rules/insights.py - the numbers of the Insights page.   [OWNER: Kong Fu Sheng]

No Flask and no database here, just Python.
"""
from datetime import timedelta                # built-in: day maths

from rules.achievements import week_start     # the Monday of a week


def weekly_mood_study(journal, today, weeks):                   # W7
    """One row per week (Monday to Sunday), oldest first, for the mood and study hours charts.
    `journal` = list of {'day', 'mood', 'hours'}. mood = the week's average, or None with no entries."""
    rows = []
    for back in range(weeks - 1, -1, -1):
        monday = week_start(today) - timedelta(weeks=back)
        days = [(monday + timedelta(days=i)).isoformat() for i in range(7)]
        entries = [e for e in journal if e['day'] in days]
        rows.append({
            'label': f"{monday.day} {monday.strftime('%b')}",
            'mood': round(sum(e['mood'] for e in entries) / len(entries), 1) if entries else None,
            'hours': round(sum(e['hours'] for e in entries), 1),
            'entries': len(entries),
        })
    return rows


# Task progress and the mood comparison (Insights part 2, W8)
MOOD_HIGH_HOURS = 2.0        # a "long study day" for the mood comparison
MIN_DAYS_PER_GROUP = 3       # each side of the comparison needs at least this many journal days


def task_progress(tasks, subjects, today):
    """The numbers of the two task charts: tasks finished on each of the last 7 days (today last),
    and % finished per subject (subjects without tasks are left out). Tasks without a subject get their own row."""
    days = [today - timedelta(days=back) for back in range(6, -1, -1)]
    per_day = [{'label': d.strftime('%a'), 'done': sum(1 for t in tasks if t['finished_on'] == d.isoformat())}
               for d in days]
    per_subject = []
    for s in subjects + [{'id': None, 'code': 'No subject'}]:
        own = [t for t in tasks if t['subject_id'] == s['id']]
        if own:
            done = sum(1 for t in own if t['status'] == 'done')
            per_subject.append({'code': s['code'], 'done': done, 'total': len(own),
                                'percent': round(done / len(own) * 100)})
    return {'per_day': per_day, 'per_subject': per_subject}


def mood_insight(journal):
    """Average mood on long study days against shorter ones. None if there is too little data:
    each side needs MIN_DAYS_PER_GROUP days, otherwise the sentence would be a guess."""
    long_days = [e['mood'] for e in journal if e['hours'] >= MOOD_HIGH_HOURS]
    short_days = [e['mood'] for e in journal if e['hours'] < MOOD_HIGH_HOURS]
    if min(len(long_days), len(short_days)) < MIN_DAYS_PER_GROUP:
        return None
    return {'long_mood': round(sum(long_days) / len(long_days), 1), 'long_days': len(long_days),
            'short_mood': round(sum(short_days) / len(short_days), 1), 'short_days': len(short_days)}
