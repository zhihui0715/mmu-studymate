"""game.py - the rules of StudyMate (no Flask, no database, just Python).

Shared file: each member edits ONLY their own marked section.
"""
from datetime import date, datetime         # built-in: dates, date + time


# ---------- [OWNER: Kong Fu Sheng] task scoring ----------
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


def stage_multiplier(t, today):                                 # W5
    """How much heavy tasks (HEAVY_TYPES) count right now: 1.0 normally, 1.2 in the last 3 teaching
    weeks, 1.5 in study leave and final exams. `t` = the 4 trimester dates, or None if not saved."""
    if t is None or today < t['start']:
        return 1.0
    if today <= t['teach_end']:
        return 1.2 if (t['teach_end'] - today).days < 21 else 1.0
    return 1.5 if today <= t['exam_end'] else 1.0


# ---------- [OWNER: Tan Yu Zhe] deadline labels (W4) ----------

def deadline_label(task, today):
    """The small text on each task card."""
    if task['status'] == 'done':
        return 'Completed'
    days = days_until(task['due'], today)
    if days < 0:                            # after W4 feedback: plain, and says how late
        return f"Overdue · {-days} day{'s' if days != -1 else ''} late"
    if days == 0:
        return 'Due today · Needs attention'   # after W4 feedback: "Needs attention" is for today
    if days == 1:
        return 'Due tomorrow'
    return f'{days} days remaining'


def time_label(stamp):
    """'2026-12-08 14:20' -> '8 Dec 2026, 14:20'. '' stays '' (after W4 feedback)."""
    if not stamp:
        return ''
    when = datetime.strptime(stamp, '%Y-%m-%d %H:%M')
    return f"{when.day} {when.strftime('%b %Y, %H:%M')}"


def describe_task(task, today):
    """Copies the task and adds what the pages need: done, overdue, today, label, pw (priority 1-4),
    created and updated (after W4 feedback; updated is '' when the task was never changed)."""
    done = task['status'] == 'done'
    return {
        **task,                             # ** = copy every key of the old dict
        'done': done,
        'overdue': (not done) and days_until(task['due'], today) < 0,
        'today': (not done) and days_until(task['due'], today) == 0,   # after W4 feedback: amber label
        'label': deadline_label(task, today),
        'pw': PRIORITY_WEIGHT[task['priority']],   # colours the tick circle
        'created': time_label(task.get('created_at', '')),
        'updated': time_label(task.get('updated_at', '')) if task.get('updated_at') != task.get('created_at') else '',
    }


# ---------- [OWNER: Zhi Hui] MMU trimester (W4, changed after W4 feedback) ----------
# The student types 4 dates on Profile, so nothing here goes out of date when MMU changes its calendar.
# `t` = {'start', 'teach_end', 'exam_start', 'exam_end'}, all date objects (app.py builds it).
# Study leave = the days between teach_end and exam_start.


def teaching_weeks(t):
    """14 for a normal MMU trimester. A part week at the end counts as a week."""
    return ((t['teach_end'] - t['start']).days + 7) // 7


def week_number(start, day):
    """Week 1 = days 0-6, Week 2 = days 7-13 ...  (// = whole-number division)."""
    return (day - start).days // 7 + 1


def check_trimester(t):
    """'' if the 4 dates are in the right order, otherwise the message to show."""
    if not t['start'] < t['teach_end']:
        return 'Teaching must end after Week 1 starts.'
    if not t['teach_end'] < t['exam_start']:
        return 'Exams must start after teaching ends.'
    if not t['exam_start'] <= t['exam_end']:
        return 'Exams cannot end before they start.'
    return ''


def trimester_status(t, today):
    """Where today is in the trimester. None if no dates are saved.
    phase: before / teaching / study / exam / ended."""
    if t is None:
        return None
    weeks = teaching_weeks(t)
    if today < t['start']:
        days = (t['start'] - today).days
        return {'label': f"Trimester starts in {days} day{'s' if days != 1 else ''}", 'percent': 0,
                'phase': 'before', 'weeks': weeks}
    if today <= t['teach_end']:
        week = week_number(t['start'], today)
        return {'label': f"Week {week} of {weeks}", 'percent': week / weeks * 100,
                'phase': 'teaching', 'week': week, 'weeks': weeks}
    if today < t['exam_start']:
        return {'label': 'Study leave', 'percent': 100, 'phase': 'study', 'weeks': weeks}
    if today <= t['exam_end']:
        return {'label': 'Final exams', 'percent': 100, 'phase': 'exam', 'weeks': weeks}
    return {'label': 'Trimester ended', 'percent': 100, 'phase': 'ended', 'weeks': weeks}


# ---------- [OWNER: Zhi Hui] XP and levels (W5) ----------

DAILY_XP_CAP = 150                          # the most XP a student can earn in one day
JOURNAL_XP = 10                             # XP for the day's journal entry (paid from W7)


def xp_needed(level):
    """XP needed to finish a level: 100 for level 1, 200 for level 2 ..."""
    return 100 * level


def gain_xp(user, amount, today):
    """Adds XP to `user` (a dict), applies the DAILY CAP and handles level-ups.
    Returns {'given': XP really added, 'leveled_up': True/False}. The caller saves `user`."""
    if user['xp_today_date'] != today.isoformat():   # a new day: the cap starts again
        user['xp_today'] = 0
        user['xp_today_date'] = today.isoformat()

    given = min(amount, max(0, DAILY_XP_CAP - user['xp_today']))
    user['xp_today'] += given
    user['xp'] += given

    leveled_up = False
    while user['xp'] >= xp_needed(user['level']):   # enough XP: next level, keep the rest
        user['xp'] -= xp_needed(user['level'])
        user['level'] += 1
        leveled_up = True
    return {'given': given, 'leveled_up': leveled_up}


def complete_task(user, task, earned_badges, today):
    """Reward rules for finishing a task (agreed with Tan). Changes `user` but does not save it.
    XP is paid only the first time (task['xp_given']), so moving a card back and forth cannot farm XP.
    Priority x 10 XP, plus 10 for anything that is not a 'Study task'.
    W5: XP and levels only. W6 adds the streak and badges (earned_badges is used then)."""
    if task['xp_given']:
        return {'message': 'Back in Completed. No extra XP for the same task.',
                'given': 0, 'bursts': 0, 'first_time': False}
    bonus = 0 if task['type'] == 'Study task' else 10
    result = gain_xp(user, PRIORITY_WEIGHT[task['priority']] * 10 + bonus, today)
    if result['leveled_up']:
        message = f"Level up! You reached level {user['level']}"
    elif result['given'] < 1:
        message = 'Task completed. Daily XP cap reached, rest is part of studying.'
    else:
        message = f"Task completed. +{result['given']} XP"
    return {'message': message, 'given': result['given'],
            'bursts': 4 if result['leveled_up'] else 2, 'first_time': True}
