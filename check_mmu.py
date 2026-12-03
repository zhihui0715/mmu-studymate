"""check_mmu.py - automatic checks. Run before every pull request:  python check_mmu.py

Each member adds checks in their own section.
W2: Kong's urgency and task_score. W4: Kong's top 3 order, Tan's deadline labels, Zhi Hui's trimester.
"""
from datetime import date, timedelta

import game


def close(a, b):
    """Equal, ignoring tiny rounding."""
    return abs(a - b) < 1e-9


# ---------- [OWNER: Kong Fu Sheng] urgency and task_score ----------
TODAY = date(2026, 11, 20)

assert close(game.urgency(0), 1.0) and close(game.urgency(1), 0.5) and close(game.urgency(3), 0.25)
assert game.urgency(-1) > game.urgency(0)                       # late is more urgent than due today
assert close(game.urgency(-10), 2.0) and close(game.urgency(-400), 2.0)   # capped

# Worked example 1: High, due tomorrow, subject weight 2  ->  3 x 0.5 x 2 = 3.0
ex1 = {'priority': 'High', 'due': '2026-11-21', 'subject_weight': 2, 'type': 'Assignment'}
assert close(game.task_score(ex1, TODAY), 3.0)

# Worked example 2: Critical exam, due in 3 days, weight 1.5, exam stage 1.5  ->  4 x 0.25 x 1.5 x 1.5 = 2.25
ex2 = {'priority': 'Critical', 'due': '2026-11-23', 'subject_weight': 1.5, 'type': 'Exam'}
assert close(game.task_score(ex2, TODAY, stage=1.5), 2.25)
assert close(game.task_score(ex2, TODAY), 1.5)                  # no stage: no boost


# ---------- [OWNER: Kong Fu Sheng] today's top 3 order (W4) ----------
# Same ranking as routes/dashboard.py: highest task_score first.
def top3(tasks, today):
    return [t['name'] for t in sorted(tasks, key=lambda t: game.task_score(t, today), reverse=True)[:3]]

pool = [
    {'name': 'A', 'priority': 'Low', 'due': '2026-11-20', 'subject_weight': 1},       # 1 x 1.0 x 1  = 1.0
    {'name': 'B', 'priority': 'High', 'due': '2026-11-21', 'subject_weight': 2},      # 3 x 0.5 x 2  = 3.0
    {'name': 'C', 'priority': 'Critical', 'due': '2026-11-19', 'subject_weight': 1},  # 4 x 1.1 x 1  = 4.4 (late)
    {'name': 'D', 'priority': 'Medium', 'due': '2026-11-30', 'subject_weight': 1.5},  # 2 x 1/11 x 1.5 = 0.27
]
assert top3(pool, TODAY) == ['C', 'B', 'A'], top3(pool, TODAY)


# ---------- [OWNER: Tan Yu Zhe] deadline labels (W4) ----------
def label(due, status='todo'):
    return game.deadline_label({'due': due, 'status': status}, TODAY)

assert label('2026-11-20') == 'Due today'
assert label('2026-11-21') == 'Due tomorrow'
assert label('2026-11-25') == '5 days remaining'
assert label('2026-11-19') == 'Needs attention'                 # late
assert label('2026-11-19', 'done') == 'Completed'               # done beats late
card = game.describe_task({'due': '2026-11-18', 'status': 'todo', 'priority': 'High'}, TODAY)
assert card['overdue'] and not card['done'] and card['pw'] == 3


# ---------- [OWNER: Zhi Hui] MMU trimester (W4) ----------
start = date(2026, 11, 9)                                       # Week 1 of Term 2630
assert game.week_number(start, date(2026, 11, 16)) == 2         # schedule check: 16 Nov = Week 2
assert game.week_number(start, date(2026, 12, 1)) == 4
assert game.trimester_status(None, TODAY) is None               # no date saved
assert game.trimester_status(start, date(2026, 11, 1))['label'] == 'Week of Immersion'
assert game.trimester_status(start, date(2026, 10, 31))['label'] == 'Trimester starts in 9 days'
assert game.trimester_status(start, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert game.trimester_status(start, date(2027, 2, 15))['label'] == 'Study leave'
assert game.trimester_status(start, date(2027, 2, 18))['label'] == 'Final exams'
assert game.trimester_status(start, date(2027, 3, 8))['label'] == 'Trimester ended'
assert game.trimester_status(start, TODAY)['term'] == '2630'
typed = date(2026, 1, 5)                                        # a hand-typed date: default 14 + 3 + 15 days
assert game.trimester_status(typed, typed + timedelta(weeks=14))['label'] == 'Study leave'
assert game.trimester_status(typed, typed + timedelta(weeks=14, days=3))['label'] == 'Final exams'

print('check_mmu.py: all checks passed')
    