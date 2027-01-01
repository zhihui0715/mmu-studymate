"""check_workload.py - automatic checks of the task score, sort orders and weekly workload.   [OWNER: Kong Fu Sheng]

Run before every pull request:  python check_workload.py
"""
from datetime import date, timedelta

import rules


def close(a, b):
    """Equal, ignoring tiny rounding."""
    return abs(a - b) < 1e-9


# ---------- urgency and task_score ----------
TODAY = date(2026, 11, 20)

assert close(rules.urgency(0), 1.0) and close(rules.urgency(1), 0.5) and close(rules.urgency(3), 0.25)
assert rules.urgency(-1) > rules.urgency(0)                       # late is more urgent than due today
assert close(rules.urgency(-10), 2.0) and close(rules.urgency(-400), 2.0)   # capped

# Worked example 1: High, due tomorrow, subject weight 2  ->  3 x 0.5 x 2 = 3.0
ex1 = {'priority': 'High', 'due': '2026-11-21', 'subject_weight': 2, 'type': 'Assignment'}
assert close(rules.task_score(ex1, TODAY), 3.0)

# Worked example 2: Critical exam, due in 3 days, weight 1.5, exam stage 1.5  ->  4 x 0.25 x 1.5 x 1.5 = 2.25
ex2 = {'priority': 'Critical', 'due': '2026-11-23', 'subject_weight': 1.5, 'type': 'Exam'}
assert close(rules.task_score(ex2, TODAY, stage=1.5), 2.25)
assert close(rules.task_score(ex2, TODAY), 1.5)                  # no stage: no boost


# ---------- order inside the dashboard sections (W4; W6: Top 5 removed) ----------
# Same ranking as routes/dashboard.py: rules.rank_tasks.
def names(tasks, today):
    return [t['name'] for t in rules.rank_tasks(tasks, today)]

pool = [
    {'id': 1, 'name': 'A', 'priority': 'Low', 'due': '2026-11-20', 'subject_weight': 1},       # 1 x 1.0 x 1  = 1.0
    {'id': 2, 'name': 'B', 'priority': 'High', 'due': '2026-11-21', 'subject_weight': 2},      # 3 x 0.5 x 2  = 3.0
    {'id': 3, 'name': 'C', 'priority': 'Critical', 'due': '2026-11-19', 'subject_weight': 1},  # 4 x 1.1 x 1  = 4.4 (late)
    {'id': 4, 'name': 'D', 'priority': 'Medium', 'due': '2026-11-30', 'subject_weight': 1.5},  # 2 x 1/11 x 1.5 = 0.27
]
assert names(pool, TODAY) == ['C', 'B', 'A', 'D'], names(pool, TODAY)

# The supervisor's question: 4 tasks with exactly the same info -> the one added first comes first
same = [{'id': i, 'name': f'T{i}', 'priority': 'High', 'due': '2026-11-22', 'subject_weight': 1}
        for i in (4, 2, 3, 1)]                                       # shuffled on purpose
assert names(same, TODAY) == ['T1', 'T2', 'T3', 'T4'], names(same, TODAY)

# Same score but different due dates -> the earlier due date comes first
# P: High, due in 2 days = 3 x 1/3 = 1.0      Q: Low, due today = 1 x 1.0 = 1.0
tie = [{'id': 1, 'name': 'P', 'priority': 'High', 'due': '2026-11-22', 'subject_weight': 1},
       {'id': 2, 'name': 'Q', 'priority': 'Low', 'due': '2026-11-20', 'subject_weight': 1}]
assert close(rules.task_score(tie[0], TODAY), rules.task_score(tie[1], TODAY))
assert names(tie, TODAY) == ['Q', 'P'], names(tie, TODAY)


# ---------- exam-period weighting (W5) ----------
t = {'teach_start': date(2026, 11, 9), 'teach_end': date(2027, 2, 14),
     'study_start': date(2027, 2, 15), 'study_end': date(2027, 2, 17),
     'exam_start': date(2027, 2, 18), 'exam_end': date(2027, 3, 7)}
# Term 2630: teaching ends 14 Feb, study week 15-17 Feb, exams 18 Feb to 7 Mar
assert rules.stage_multiplier(None, TODAY) == 1.0                  # no dates saved
assert rules.stage_multiplier(t, date(2026, 12, 8)) == 1.0         # normal week
assert rules.stage_multiplier(t, date(2027, 1, 25)) == 1.2         # last 3 teaching weeks
assert rules.stage_multiplier(t, date(2027, 2, 16)) == 1.5         # study week
assert rules.stage_multiplier(t, date(2027, 3, 7)) == 1.5          # last exam day
assert rules.stage_multiplier(t, date(2027, 3, 8)) == 1.0          # trimester over


# W6: Dashboard sort buttons (rules.sort_tasks). Every order ends with the id, so ties never swap.
def task(i, priority, due, code):
    return {'id': i, 'priority': priority, 'due': due, 'subject_id': i, 'subject_code': code, 'subject_weight': 1, 'type': 'Assignment'}
sample = [task(1, 'Low', '2026-12-10', 'CSP1123'), task(2, 'Critical', '2026-12-20', 'CMT1134'),
          task(3, 'High', '2026-12-10', 'LAE1113'), task(4, 'Critical', '2026-12-12', 'CSP1123')]
ids = lambda how: [t['id'] for t in rules.sort_tasks(sample, how, TODAY)]
assert ids('priority') == [4, 2, 3, 1]       # Critical first; same priority: earlier due first
assert ids('due') == [3, 1, 4, 2]            # earliest first; same date: higher priority first
assert ids('subject') == [2, 1, 4, 3]        # CMT < CSP < LAE; same subject: earlier due first
sample[1]['subject_id'], sample[1]['subject_code'] = None, 'No subject'
assert ids('subject')[-1] == sample[1]['id']   # W8: a task without a subject goes last
assert ids('smart') == ids('nonsense') == [t['id'] for t in rules.rank_tasks(sample, TODAY)]   # default


# W6: weekly workload (rules.weekly_workload). Each past week has one Medium task due 2 days after that
# week's start: score 2 x 1/3. Usual = (0.667 x 4) / 4.
def wtask(i, due, status='todo', finished='', created='2026-10-01 09:00', priority='Medium'):
    return {'id': i, 'priority': priority, 'due': due.isoformat(), 'subject_weight': 1, 'type': 'Assignment',
            'status': status, 'finished_on': finished, 'created_at': created}
past = [wtask(10 + k, TODAY - timedelta(days=7 * k - 2), 'done', (TODAY - timedelta(days=7 * k - 3)).isoformat())
        for k in range(1, 5)]
usual = 4 * (2 / 3) / 4
w = rules.weekly_workload(past, TODAY)
assert w['has_history'] and abs(w['average'] - usual) < 1e-9 and w['level'] == 'Low'     # nothing due now
heavy = past + [wtask(1, TODAY, priority='Critical'), wtask(2, TODAY + timedelta(days=1), priority='High')]
assert rules.weekly_workload(heavy, TODAY)['level'] == 'High'                               # 4 + 1.5 > 1.5 x usual
same = past + [wtask(3, TODAY + timedelta(days=2))]
assert rules.weekly_workload(same, TODAY)['level'] == 'Moderate'                            # same as usual
assert rules.weekly_workload([wtask(4, TODAY)], TODAY)['level'] == 'Not enough history'     # no past weeks
late = [dict(t, created_at=TODAY.isoformat() + ' 08:00') for t in past]                    # added today:
assert not rules.weekly_workload(late, TODAY)['has_history']                               # not in past weeks


# W7: the workload chart. 4 past weeks (oldest first), then this week = the dashboard card's score.
bars = rules.workload_history(heavy, TODAY)
assert [b['label'] for b in bars] == ['23 Oct', '30 Oct', '6 Nov', '13 Nov', 'This week']
assert all(abs(b['score'] - 0.67) < 1e-9 for b in bars[:4])                                # 2 x 1/3 each past week
assert bars[4]['score'] == round(rules.weekly_workload(heavy, TODAY)['score'], 2) == 5.5    # 4 + 1.5

print('check_workload.py: all checks passed')
