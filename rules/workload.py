"""rules/workload.py - task score, sort orders and weekly workload.   [OWNER: Kong Fu Sheng]

No Flask and no database here, just Python.
"""
from datetime import date, timedelta          # built-in: dates, day maths

# task_score = priority weight x urgency x subject weight   (proposal formula)

PRIORITY_WEIGHT = {'Low': 1, 'Medium': 2, 'High': 3, 'Critical': 4}
HEAVY_TYPES = ('Exam', 'Test', 'Project')   # count extra near exams (stage_multiplier, W5)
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


def rank_tasks(tasks, today, stage=1.0):
    """Most important first (after W4 feedback, the order is now a fixed rule):
    1. higher task_score   2. same score: earlier due date   3. still the same: created first (smaller id).
    W5: `stage` from stage_multiplier."""
    return sorted(tasks, key=lambda t: (-task_score(t, today, stage), t['due'], t['id']))


# W6: other orders the student can pick on the Dashboard. 'smart' = rank_tasks above.
# (key, button text, line that explains the order)
SORTS = (
    ('smart', 'Smart', 'Most important first: priority x how close the deadline is x subject weight. '
                       'Same score: earlier due date first, then the task added first.'),
    ('priority', 'Priority', 'Critical first, then High, Medium, Low. Same priority: earlier due date first.'),
    ('due', 'Due date', 'Earliest due date first. Same date: higher priority first.'),
    ('subject', 'Subject', 'Grouped by subject code (A to Z), tasks without a subject last. Same subject: earlier due date first.'),
)
SORT_KEYS = [key for key, _, _ in SORTS]


def sort_tasks(tasks, how, today, stage=1.0):
    """Orders the tasks the way the student picked (`how` = one of SORT_KEYS; anything else = smart).
    Every order ends with t['id'], so tasks that tie always stay in the same order."""
    if how == 'priority':
        return sorted(tasks, key=lambda t: (-PRIORITY_WEIGHT[t['priority']], t['due'], t['id']))
    if how == 'due':
        return sorted(tasks, key=lambda t: (t['due'], -PRIORITY_WEIGHT[t['priority']], t['id']))
    if how == 'subject':
        # W8: tasks without a subject go last (False sorts before True)
        return sorted(tasks, key=lambda t: (t['subject_id'] is None, t['subject_code'], t['due'], t['id']))
    return rank_tasks(tasks, today, stage)


# W6: weekly workload (proposal section 6.11)
#   week score = the task_score of every open task due in the next 7 days, added up
#   then compared with the student's OWN usual: the average week score of the last 4 weeks.
HISTORY_WEEKS = 4            # weeks averaged for "your usual"
MIN_HISTORY_WEEKS = 2        # weeks with tasks needed before there is a usual to compare with
HIGH_RATIO = 1.5             # more than 1.5x your usual = High
LOW_RATIO = 0.7              # less than 0.7x your usual = Low
DEFAULT_BASELINE = 2.0       # only sizes the bar while there is no usual yet


def past_week_score(tasks, as_of):
    """The week score as it looked on day `as_of`: tasks due in the 7 days from `as_of` that already
    existed then (created_at) and were not finished yet (finished_on). Returns (score, task count)."""
    score, count = 0.0, 0
    for t in tasks:
        if t.get('created_at', '')[:10] > as_of.isoformat():
            continue                         # added after that day
        if t['status'] == 'done' and t['finished_on'] and t['finished_on'] < as_of.isoformat():
            continue                         # already finished by that day
        if 0 <= days_until(t['due'], as_of) <= 6:
            score += task_score(t, as_of)
            count += 1
    return score, count


def weekly_workload(tasks, today, stage=1.0):
    """{'score', 'average', 'level', 'has_history'}. `tasks` = all tasks of this trimester (done ones too,
    they are needed for the past weeks). Overdue tasks count in this week's score.
    Level: High / Moderate / Low, or 'Not enough history' before MIN_HISTORY_WEEKS weeks had tasks."""
    this_week = [t for t in tasks if t['status'] != 'done' and days_until(t['due'], today) <= 6]
    score = sum(task_score(t, today, stage) for t in this_week)
    past = [past_week_score(tasks, today - timedelta(days=7 * k)) for k in range(1, HISTORY_WEEKS + 1)]
    if sum(1 for _, count in past if count) < MIN_HISTORY_WEEKS:
        return {'score': score, 'average': None, 'level': 'Not enough history', 'has_history': False}
    average = sum(week for week, _ in past) / HISTORY_WEEKS
    if score > HIGH_RATIO * average:
        level = 'High'
    elif score < LOW_RATIO * average:
        level = 'Low'
    else:
        level = 'Moderate'
    return {'score': score, 'average': average, 'level': level, 'has_history': True}


def workload_history(tasks, today, stage=1.0):                  # W7
    """The bars of the workload chart, oldest first: the past HISTORY_WEEKS weeks, then this week.
    Each row: {'label', 'score'}. The numbers are the same ones weekly_workload compares."""
    rows = []
    for back in range(HISTORY_WEEKS, 0, -1):
        as_of = today - timedelta(days=7 * back)
        rows.append({'label': f"{as_of.day} {as_of.strftime('%b')}", 'score': round(past_week_score(tasks, as_of)[0], 2)})
    rows.append({'label': 'This week', 'score': round(weekly_workload(tasks, today, stage)['score'], 2)})
    return rows


def stage_multiplier(t, today):                                 # W5
    """How much heavy tasks (HEAVY_TYPES) count right now: 1.0 normally, 1.2 in the last 3 teaching
    weeks, 1.5 in the study week and final exams. `t` = the trimester dates, or None if not saved."""
    if t is None or today < t['teach_start']:
        return 1.0
    if today <= t['teach_end']:
        return 1.2 if (t['teach_end'] - today).days < 21 else 1.0
    return 1.5 if today <= t['exam_end'] else 1.0
