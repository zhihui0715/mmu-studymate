"""check_mmu.py - automatic checks. Run before every pull request:  python check_mmu.py

Each member adds checks in their own section.
W2: Kong's urgency and task_score. W4: Kong's top 3 order, Tan's deadline labels, Zhi Hui's trimester.
After W4 feedback: Kong's tie rule + no overdue in top 5, Tan's time labels, Zhi Hui's 4 typed dates.
W5: Kong's stage_multiplier, Zhi Hui's daily XP cap and XP paid once.
"""
from datetime import date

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


# ---------- [OWNER: Kong Fu Sheng] top 5 order (W4, changed after W4 feedback) ----------
# Same ranking as routes/dashboard.py: game.rank_tasks, overdue tasks left out of the top 5.
def top5(tasks, today):
    return [t['name'] for t in game.rank_tasks(tasks, today) if game.days_until(t['due'], today) >= 0][:5]

def names(tasks, today):
    return [t['name'] for t in game.rank_tasks(tasks, today)]

pool = [
    {'id': 1, 'name': 'A', 'priority': 'Low', 'due': '2026-11-20', 'subject_weight': 1},       # 1 x 1.0 x 1  = 1.0
    {'id': 2, 'name': 'B', 'priority': 'High', 'due': '2026-11-21', 'subject_weight': 2},      # 3 x 0.5 x 2  = 3.0
    {'id': 3, 'name': 'C', 'priority': 'Critical', 'due': '2026-11-19', 'subject_weight': 1},  # 4 x 1.1 x 1  = 4.4 (late)
    {'id': 4, 'name': 'D', 'priority': 'Medium', 'due': '2026-11-30', 'subject_weight': 1.5},  # 2 x 1/11 x 1.5 = 0.27
]
assert names(pool, TODAY) == ['C', 'B', 'A', 'D'], names(pool, TODAY)
assert top5(pool, TODAY) == ['B', 'A', 'D'], top5(pool, TODAY)        # C is late: not in the top 5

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

# Only 5 come out of the top 5
many = [dict(t, id=i, name=f'M{i}') for i, t in enumerate(same * 2)]
assert len(top5(many, TODAY)) == 5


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


# ---------- [OWNER: Zhi Hui] MMU trimester (W4, changed after W4 feedback) ----------
# Term 2630 dates, typed in as a student would
t = {'start': date(2026, 11, 9), 'teach_end': date(2027, 2, 14),
     'exam_start': date(2027, 2, 18), 'exam_end': date(2027, 3, 7)}
assert game.week_number(t['start'], date(2026, 11, 16)) == 2     # schedule check: 16 Nov = Week 2
assert game.week_number(t['start'], date(2026, 12, 1)) == 4
assert game.teaching_weeks(t) == 14
assert game.trimester_status(None, TODAY) is None                # no dates saved
assert game.trimester_status(t, date(2026, 10, 31))['label'] == 'Trimester starts in 9 days'
assert game.trimester_status(t, date(2026, 11, 8))['label'] == 'Trimester starts in 1 day'
assert game.trimester_status(t, date(2026, 11, 9))['label'] == 'Week 1 of 14'
assert game.trimester_status(t, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert game.trimester_status(t, date(2027, 2, 15))['label'] == 'Study leave'
assert game.trimester_status(t, date(2027, 2, 17))['label'] == 'Study leave'
assert game.trimester_status(t, date(2027, 2, 18))['label'] == 'Final exams'
assert game.trimester_status(t, date(2027, 3, 7))['label'] == 'Final exams'
assert game.trimester_status(t, date(2027, 3, 8))['label'] == 'Trimester ended'

# A shorter trimester typed by hand: 7 teaching weeks, no study leave (exams start the next day)
short = {'start': date(2026, 6, 1), 'teach_end': date(2026, 7, 19),
         'exam_start': date(2026, 7, 20), 'exam_end': date(2026, 7, 31)}
assert game.trimester_status(short, date(2026, 7, 19))['label'] == 'Week 7 of 7'
assert game.trimester_status(short, date(2026, 7, 20))['label'] == 'Final exams'

# Dates in the wrong order are refused
assert game.check_trimester(t) == ''
assert game.check_trimester(dict(t, teach_end=date(2026, 11, 1))) == 'Teaching must end after Week 1 starts.'
assert game.check_trimester(dict(t, exam_start=date(2027, 2, 1))) == 'Exams must start after teaching ends.'
assert game.check_trimester(dict(t, exam_end=date(2027, 2, 17))) == 'Exams cannot end before they start.'


# ---------- [OWNER: Kong Fu Sheng] exam-period weighting (W5) ----------
# t = the Term 2630 dates above: teaching ends 14 Feb, exams 18 Feb to 7 Mar
assert game.stage_multiplier(None, TODAY) == 1.0                  # no dates saved
assert game.stage_multiplier(t, date(2026, 12, 8)) == 1.0         # normal week
assert game.stage_multiplier(t, date(2027, 1, 25)) == 1.2         # last 3 teaching weeks
assert game.stage_multiplier(t, date(2027, 2, 16)) == 1.5         # study leave
assert game.stage_multiplier(t, date(2027, 3, 7)) == 1.5          # last exam day
assert game.stage_multiplier(t, date(2027, 3, 8)) == 1.0          # trimester over


# ---------- [OWNER: Zhi Hui] XP, daily cap and levels (W5) ----------
DAY = date(2026, 12, 8)
student = {'xp': 0, 'level': 1, 'xp_today': 0, 'xp_today_date': ''}
assert game.gain_xp(student, 60, DAY) == {'given': 60, 'leveled_up': False}
assert game.gain_xp(student, 60, DAY) == {'given': 60, 'leveled_up': True}    # 120 XP: level 2, 20 left
assert student['level'] == 2 and student['xp'] == 20 and student['xp_today'] == 120
assert game.gain_xp(student, 60, DAY)['given'] == 30                         # stops at the cap of 150
assert game.gain_xp(student, 60, DAY)['given'] == 0
assert student['xp_today'] == game.DAILY_XP_CAP
assert game.gain_xp(student, 60, date(2026, 12, 9))['given'] == 60           # next day: cap starts again

# A High task pays 3 x 10 + 10 = 40 XP, but only the first time
fresh = {'xp': 0, 'level': 1, 'xp_today': 0, 'xp_today_date': ''}
task = {'priority': 'High', 'type': 'Assignment', 'xp_given': 0}
assert game.complete_task(fresh, task, (), DAY)['given'] == 40
assert game.complete_task(fresh, dict(task, xp_given=1), (), DAY)['given'] == 0   # moved back and done again
assert fresh['xp'] == 40

print('check_mmu.py: all checks passed')
