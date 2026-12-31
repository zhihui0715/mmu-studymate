"""check_insights.py - automatic checks of the Insights page.   [OWNER: Kong Fu Sheng]

Run before every pull request:  python check_insights.py
"""
from datetime import date

import rules

DAY = date(2026, 12, 29)


# ---------- mood and study hours per week (W7) ----------
# Tue 29 Dec 2026: this week starts Mon 28 Dec
rows = rules.weekly_mood_study([{'day': '2026-12-21', 'mood': 4, 'hours': 2}, {'day': '2026-12-27', 'mood': 3, 'hours': 1.5},
                               {'day': '2026-12-28', 'mood': 5, 'hours': 1}], date(2026, 12, 29), 3)
assert [r['label'] for r in rows] == ['14 Dec', '21 Dec', '28 Dec']
assert [r['mood'] for r in rows] == [None, 3.5, 5]                         # None = no entries that week
assert [r['hours'] for r in rows] == [0, 3.5, 1]


# ---------- task progress and mood sentence (W8) ----------
done = [{'subject_id': 1, 'status': 'done', 'finished_on': '2026-12-29'},
        {'subject_id': 1, 'status': 'todo', 'finished_on': ''},
        {'subject_id': 1, 'status': 'done', 'finished_on': '2026-12-22'}]  # 7 days ago: not in the last 7 days
progress = rules.task_progress(done, [{'id': 1, 'code': 'A'}, {'id': 2, 'code': 'B'}], DAY)
assert [d['done'] for d in progress['per_day']] == [0, 0, 0, 0, 0, 0, 1] and progress['per_day'][6]['label'] == 'Tue'
assert progress['per_subject'] == [{'code': 'A', 'done': 2, 'total': 3, 'percent': 67}]    # B has no tasks
long, short = {'mood': 4, 'hours': 2}, {'mood': 3, 'hours': 1}
assert rules.mood_insight([long] * 3 + [short] * 2) is None                 # too few short days
assert rules.mood_insight([long] * 3 + [short] * 3) == {'long_mood': 4, 'long_days': 3, 'short_mood': 3, 'short_days': 3}
extra = rules.task_progress([{'subject_id': None, 'status': 'todo', 'finished_on': ''}], [], DAY)['per_subject']
assert extra == [{'code': 'No subject', 'done': 0, 'total': 1, 'percent': 0}]

print('check_insights.py: all checks passed')
