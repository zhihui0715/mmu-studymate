"""check_mmu.py - automatic checks. Run before every pull request:  python check_mmu.py

Each member adds checks in their own section.
W2: Kong's urgency and task_score. W4: Kong's top 3 order, Tan's deadline labels, Zhi Hui's trimester.
After W4 feedback: Kong's tie rule + no overdue in top 5, Tan's time labels, Zhi Hui's 4 typed dates.
W5: Kong's stage_multiplier.
W6: Kong's section order (no top 5), Zhi Hui's 6 dates + every terms/*.json file is valid; XP checks removed.
W7: Kong's workload_history, Zhi Hui's achievements and activity log.
"""
from datetime import date, timedelta

import game
from data import TERM_DATES, TERMS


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


# ---------- [OWNER: Kong Fu Sheng] order inside the dashboard sections (W4; W6: Top 5 removed) ----------
# Same ranking as routes/dashboard.py: game.rank_tasks.
def names(tasks, today):
    return [t['name'] for t in game.rank_tasks(tasks, today)]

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
assert close(game.task_score(tie[0], TODAY), game.task_score(tie[1], TODAY))
assert names(tie, TODAY) == ['Q', 'P'], names(tie, TODAY)


# ---------- [OWNER: Tan Yu Zhe] deadline labels (W4) ----------
def label(due, status='todo'):
    return game.deadline_label({'due': due, 'status': status}, TODAY)

assert label('2026-11-20') == 'Due today · Needs attention'
assert label('2026-11-21') == 'Due tomorrow'
assert label('2026-11-25') == '5 days remaining'
assert label('2026-11-19') == 'Overdue · 1 day late'            # late (after W4 feedback)
assert label('2026-11-17') == 'Overdue · 3 days late'
assert label('2026-11-19', 'done') == 'Completed'               # done beats late
card = game.describe_task({'due': '2026-11-18', 'status': 'todo', 'priority': 'High'}, TODAY)
assert card['overdue'] and not card['today'] and not card['done'] and card['pw'] == 3
due_now = game.describe_task({'due': '2026-11-20', 'status': 'todo', 'priority': 'High'}, TODAY)
assert due_now['today'] and not due_now['overdue']             # due today -> amber label

# After W4 feedback: created / updated time on each card
assert game.time_label('2026-12-08 14:20') == '8 Dec 2026, 14:20'
assert game.time_label('') == ''
fresh = {'due': '2026-11-25', 'status': 'todo', 'priority': 'Low',
         'created_at': '2026-11-20 09:05', 'updated_at': '2026-11-20 09:05'}
assert game.describe_task(fresh, TODAY)['created'] == '20 Nov 2026, 09:05'
assert game.describe_task(fresh, TODAY)['updated'] == ''        # never changed: no "Updated"
edited = dict(fresh, updated_at='2026-11-21 18:30')
assert game.describe_task(edited, TODAY)['updated'] == '21 Nov 2026, 18:30'


# ---------- [OWNER: Zhi Hui] MMU trimester (W4; W6: 6 dates) ----------
# Term 2630 dates, as the Profile page saves them
t = {'teach_start': date(2026, 11, 9), 'teach_end': date(2027, 2, 14),
     'study_start': date(2027, 2, 15), 'study_end': date(2027, 2, 17),
     'exam_start': date(2027, 2, 18), 'exam_end': date(2027, 3, 7)}
assert game.week_number(t['teach_start'], date(2026, 11, 16)) == 2     # schedule check: 16 Nov = Week 2
assert game.week_number(t['teach_start'], date(2026, 12, 1)) == 4
assert game.teaching_weeks(t) == 14
assert game.trimester_status(None, TODAY) is None                # no trimester saved
assert game.trimester_status(t, date(2026, 10, 31))['label'] == 'Trimester starts in 9 days'
assert game.trimester_status(t, date(2026, 11, 8))['label'] == 'Trimester starts in 1 day'
assert game.trimester_status(t, date(2026, 11, 9))['label'] == 'Week 1 of 14'
assert game.trimester_status(t, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert game.trimester_status(t, date(2027, 2, 15))['label'] == 'Study week'
assert game.trimester_status(t, date(2027, 2, 17))['label'] == 'Study week'
assert game.trimester_status(t, date(2027, 2, 18))['label'] == 'Final exams'
assert game.trimester_status(t, date(2027, 3, 7))['label'] == 'Final exams'
assert game.trimester_status(t, date(2027, 3, 8))['label'] == 'Trimester ended'

# Own dates with a gap: teaching ends 19 Jul, study week 22-24 Jul, exams from 27 Jul -> the gaps are a break
gap = {'teach_start': date(2026, 6, 1), 'teach_end': date(2026, 7, 19),
       'study_start': date(2026, 7, 22), 'study_end': date(2026, 7, 24),
       'exam_start': date(2026, 7, 27), 'exam_end': date(2026, 7, 31)}
assert game.trimester_status(gap, date(2026, 7, 19))['label'] == 'Week 7 of 7'
assert game.trimester_status(gap, date(2026, 7, 20))['label'] == 'Break'
assert game.trimester_status(gap, date(2026, 7, 23))['label'] == 'Study week'
assert game.trimester_status(gap, date(2026, 7, 25))['label'] == 'Break'
assert game.trimester_status(gap, date(2026, 7, 27))['label'] == 'Final exams'

# Dates in the wrong order are refused
assert game.check_trimester(t) == ''
assert game.check_trimester(dict(t, teach_end=date(2026, 11, 1))) == 'Teaching must end after Week 1 starts.'
assert game.check_trimester(dict(t, study_start=date(2027, 2, 14))) == 'The study week must start after teaching ends.'
assert game.check_trimester(dict(t, study_end=date(2027, 2, 15), study_start=date(2027, 2, 16))) == \
    'The study week cannot end before it starts.'
assert game.check_trimester(dict(t, exam_start=date(2027, 2, 17))) == 'Exams must start after the study week ends.'
assert game.check_trimester(dict(t, exam_end=date(2027, 2, 17))) == 'Exams cannot end before they start.'

# W6: no study week (the student unticks "This trimester has a study week"): study dates are None,
# teaching goes straight to exams, and any gap between them is a break
none = dict(t, study_start=None, study_end=None)
assert game.check_trimester(none) == ''
assert game.check_trimester(dict(none, exam_start=date(2027, 2, 14))) == 'Exams must start after teaching ends.'
assert game.trimester_status(none, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert game.trimester_status(none, date(2027, 2, 15))['label'] == 'Break'      # 15-17 Feb: no study week now
assert game.trimester_status(none, date(2027, 2, 18))['label'] == 'Final exams'
straight = dict(none, exam_start=date(2027, 2, 15))                           # exams the day after teaching
assert game.check_trimester(straight) == ''
assert game.trimester_status(straight, date(2027, 2, 15))['label'] == 'Final exams'

# Every term file in terms/ has its dates in the right order (a broken new file is caught here).
# A term without a study week leaves study_start and study_end as "".
for code, term in TERMS.items():
    days = {f: date.fromisoformat(term[f]) if term[f] else None for f in TERM_DATES}
    assert term['code'] == code and term['name'], code
    assert game.check_trimester(days) == '', (code, game.check_trimester(days))
assert TERMS['2630']['teach_start'] == '2026-11-09'
assert list(TERMS)[0] == '2630'                                   # newest term first in the list


# ---------- [OWNER: Kong Fu Sheng] exam-period weighting (W5) ----------
# t = the Term 2630 dates above: teaching ends 14 Feb, study week 15-17 Feb, exams 18 Feb to 7 Mar
assert game.stage_multiplier(None, TODAY) == 1.0                  # no dates saved
assert game.stage_multiplier(t, date(2026, 12, 8)) == 1.0         # normal week
assert game.stage_multiplier(t, date(2027, 1, 25)) == 1.2         # last 3 teaching weeks
assert game.stage_multiplier(t, date(2027, 2, 16)) == 1.5         # study week
assert game.stage_multiplier(t, date(2027, 3, 7)) == 1.5          # last exam day
assert game.stage_multiplier(t, date(2027, 3, 8)) == 1.0          # trimester over


# W6: Dashboard sort buttons (game.sort_tasks). Every order ends with the id, so ties never swap.
def task(i, priority, due, code):
    return {'id': i, 'priority': priority, 'due': due, 'subject_code': code, 'subject_weight': 1, 'type': 'Assignment'}
sample = [task(1, 'Low', '2026-12-10', 'CSP1123'), task(2, 'Critical', '2026-12-20', 'CMT1134'),
          task(3, 'High', '2026-12-10', 'LAE1113'), task(4, 'Critical', '2026-12-12', 'CSP1123')]
ids = lambda how: [t['id'] for t in game.sort_tasks(sample, how, TODAY)]
assert ids('priority') == [4, 2, 3, 1]       # Critical first; same priority: earlier due first
assert ids('due') == [3, 1, 4, 2]            # earliest first; same date: higher priority first
assert ids('subject') == [2, 1, 4, 3]        # CMT < CSP < LAE; same subject: earlier due first
assert ids('smart') == ids('nonsense') == [t['id'] for t in game.rank_tasks(sample, TODAY)]   # default


# W6: weekly workload (game.weekly_workload). Each past week has one Medium task due 2 days after that
# week's start: score 2 x 1/3. Usual = (0.667 x 4) / 4.
def wtask(i, due, status='todo', finished='', created='2026-10-01 09:00', priority='Medium'):
    return {'id': i, 'priority': priority, 'due': due.isoformat(), 'subject_weight': 1, 'type': 'Assignment',
            'status': status, 'finished_on': finished, 'created_at': created}
past = [wtask(10 + k, TODAY - timedelta(days=7 * k - 2), 'done', (TODAY - timedelta(days=7 * k - 3)).isoformat())
        for k in range(1, 5)]
usual = 4 * (2 / 3) / 4
w = game.weekly_workload(past, TODAY)
assert w['has_history'] and abs(w['average'] - usual) < 1e-9 and w['level'] == 'Low'     # nothing due now
heavy = past + [wtask(1, TODAY, priority='Critical'), wtask(2, TODAY + timedelta(days=1), priority='High')]
assert game.weekly_workload(heavy, TODAY)['level'] == 'High'                               # 4 + 1.5 > 1.5 x usual
same = past + [wtask(3, TODAY + timedelta(days=2))]
assert game.weekly_workload(same, TODAY)['level'] == 'Moderate'                            # same as usual
assert game.weekly_workload([wtask(4, TODAY)], TODAY)['level'] == 'Not enough history'     # no past weeks
late = [dict(t, created_at=TODAY.isoformat() + ' 08:00') for t in past]                    # added today:
assert not game.weekly_workload(late, TODAY)['has_history']                               # not in past weeks


# W7: the workload chart. 4 past weeks (oldest first), then this week = the dashboard card's score.
bars = game.workload_history(heavy, TODAY)
assert [b['label'] for b in bars] == ['23 Oct', '30 Oct', '6 Nov', '13 Nov', 'This week']
assert all(abs(b['score'] - 0.67) < 1e-9 for b in bars[:4])                                # 2 x 1/3 each past week
assert bars[4]['score'] == round(game.weekly_workload(heavy, TODAY)['score'], 2) == 5.5    # 4 + 1.5


# ---------- [OWNER: Zhi Hui] achievements (W7) ----------
# TODAY is a Friday, so its week is Mon 16 Nov to Sun 22 Nov 2026
def ftask(finished, due='2026-11-20'):
    return {'due': due, 'finished_on': finished}

def got(tasks=(), days=(), today=TODAY):
    return {a['key']: a for a in game.achievements(list(tasks), list(days), today)}

assert game.week_start(TODAY) == date(2026, 11, 16) == game.week_start(date(2026, 11, 22))
assert not any(a['done'] for a in got().values())                                          # new account
assert got([ftask('2026-11-20')])['first']['done']
four = [ftask('2026-11-17')] * 4
assert got(four)['week5']['have'] == 4 and not got(four)['week5']['done']
assert got(four + [ftask('2026-11-22')])['week5']['done']                                  # 5th in one week
assert not got(four + [ftask('2026-11-23')])['week5']['done']                              # Monday = next week
assert got(four + [ftask('2026-11-22')], today=date(2026, 12, 20))['week5']['done']        # stays unlocked
assert got([ftask('2026-11-17')])['early']['done']                                         # 3 days early
assert not got([ftask('2026-11-18')])['early']['done']                                     # only 2
assert got([ftask('2026-11-20')] * 19)['tasks20']['have'] == 19
assert got([ftask('2026-11-20')] * 20)['tasks20']['done']
week = [(TODAY - timedelta(days=i)).isoformat() for i in range(7)]
assert got(days=week)['streak7']['done']
assert got(days=week[1:])['streak7']['have'] == 6                                          # not lost before tonight
assert got(days=week[:3] + week[4:])['streak7']['have'] == 3                               # a missed day breaks it
assert got(days=week[2:])['streak7']['have'] == 0                                          # last entry 2 days ago


# ---------- [OWNER: Zhi Hui] activity log (W7) ----------
log = [{'action': 'Completed: Quiz', 'created_at': '2026-11-20 14:32'}, {'action': 'Logged in', 'created_at': '2026-11-20 09:05'},
       {'action': 'Logged out', 'created_at': '2026-11-19 22:10'}, {'action': 'Signed up', 'created_at': '2026-11-02 08:00'}]
days = game.activity_by_day(log, TODAY)
assert [d['label'] for d in days] == ['Today', 'Yesterday', '2 November 2026']
assert days[0]['rows'] == [{'time': '14:32', 'action': 'Completed: Quiz'}, {'time': '09:05', 'action': 'Logged in'}]
assert game.activity_by_day([], TODAY) == []


print('check_mmu.py: all checks passed')
