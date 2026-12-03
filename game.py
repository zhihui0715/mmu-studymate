"""game.py - the rules of StudyMate (no Flask, no database, just Python).

Shared file: each member edits ONLY their own marked section.
"""
from datetime import date, timedelta            # built-in: dates

from data import TRIMESTERS                 # project file (W4, Zhi Hui)

# ---------- [OWNER: Kong Fu Sheng] task scoring ----------
# task_score = priority weight x urgency x subject weight   (proposal formula)

PRIORITY_WEIGHT = {'Low': 1, 'Medium': 2, 'High': 3, 'Critical': 4}
HEAVY_TYPES = ('Exam', 'Test', 'Project')   # count extra in exam weeks (stage, used from W6)
OVERDUE_STEP = 0.1                          # extra urgency per day late
OVERDUE_MAX_DAYS = 10                       # late days stop counting after this (max urgency 2.0)


def days_until(date_text, today):
    """Whole days from today. Negative = already passed."""
    return (date.fromisoformat(date_text) - today).days


def urgency(days_left):
    """Due today = 1.0, tomorrow = 0.5, in 3 days = 0.25. Late tasks go above 1.0, capped at 2.0."""
    if days_left < 0:
        return 1.0 + OVERDUE_STEP * min(-days_left, OVERDUE_MAX_DAYS)
    return 1 / (days_left + 1)              # +1 so "due today" never divides by zero


def task_score(task, today, stage=1.0):
    """`task` needs: priority, due, subject_weight (and type). Heavy types are multiplied by `stage`."""
    boost = stage if task.get('type') in HEAVY_TYPES else 1.0
    return PRIORITY_WEIGHT[task['priority']] * urgency(days_until(task['due'], today)) * task['subject_weight'] * boost

# ---------- [OWNER: Zhi Hui] MMU trimester (W4) ----------
# Known terms use the dates in data.TRIMESTERS. Any other Week 1 date uses the usual
# MMU shape: 14 teaching weeks, 3 days study leave, 15 days of exams.
DEFAULT_TEACHING_WEEKS = 14
DEFAULT_STUDY_DAYS = 3
DEFAULT_EXAM_DAYS = 15


def _day(text):
    """'2026-11-09' -> date(2026, 11, 9)."""
    return date.fromisoformat(text)


def trimester_dates(start):
    """Key dates of the trimester whose Week 1 starts on `start`.
    Returns term ('2630' or '' if typed by hand), win_start, teach_end, study_end, exam_end, weeks."""
    for code, term in TRIMESTERS.items():
        if _day(term['teach'][0]) == start:            # one of the official MMU terms
            teach_end = _day(term['teach'][1])
            return {'term': code, 'win_start': _day(term['win'][0]), 'teach_end': teach_end,
                    'study_end': _day(term['study'][1]), 'exam_end': _day(term['exam'][1]),
                    'weeks': ((teach_end - start).days + 1) // 7}
    # a date typed by hand: count forward from it
    teach_end = start + timedelta(weeks=DEFAULT_TEACHING_WEEKS) - timedelta(days=1)
    study_end = teach_end + timedelta(days=DEFAULT_STUDY_DAYS)
    return {'term': '', 'win_start': None, 'teach_end': teach_end, 'study_end': study_end,
            'exam_end': study_end + timedelta(days=DEFAULT_EXAM_DAYS), 'weeks': DEFAULT_TEACHING_WEEKS}


def week_number(start, day):
    """Week 1 = days 0-6, Week 2 = days 7-13 ...  (// = whole-number division)."""
    return (day - start).days // 7 + 1


def trimester_status(start, today):
    """Where today is in the trimester. None if no date is saved.
    phase: before / win / teaching / study / exam / ended."""
    if start is None:
        return None
    t = trimester_dates(start)
    if today < start:
        if t['win_start'] and today >= t['win_start']:
            return {'label': 'Week of Immersion', 'percent': 0, 'phase': 'win', 'term': t['term']}
        days = (start - today).days
        return {'label': f"Trimester starts in {days} day{'s' if days != 1 else ''}", 'percent': 0,
                'phase': 'before', 'term': t['term']}
    if today <= t['teach_end']:
        week = week_number(start, today)
        return {'label': f"Week {week} of {t['weeks']}", 'percent': week / t['weeks'] * 100,
                'phase': 'teaching', 'term': t['term'], 'week': week, 'weeks': t['weeks']}
    if today <= t['study_end']:
        return {'label': 'Study leave', 'percent': 100, 'phase': 'study', 'term': t['term']}
    if today <= t['exam_end']:
        return {'label': 'Final exams', 'percent': 100, 'phase': 'exam', 'term': t['term']}
    return {'label': 'Trimester ended', 'percent': 100, 'phase': 'ended', 'term': t['term']}

# ---------- [OWNER: Tan Yu Zhe] deadline labels (W4) ----------

def deadline_label(task, today):
    """The small text on each task card."""
    if task['status'] == 'done':
        return 'Completed'
    days = days_until(task['due'], today)
    if days < 0:
        return 'Needs attention'            # late: a kind word instead of "Overdue"
    if days == 0:
        return 'Due today'
    if days == 1:
        return 'Due tomorrow'
    return f'{days} days remaining'


def describe_task(task, today):
    """Copies the task and adds what the pages need: done, overdue, label, pw (priority 1-4)."""
    done = task['status'] == 'done'
    return {
        **task,                             # ** = copy every key of the old dict
        'done': done,
        'overdue': (not done) and days_until(task['due'], today) < 0,
        'label': deadline_label(task, today),
        'pw': PRIORITY_WEIGHT[task['priority']],   # colours the tick circle
    }

