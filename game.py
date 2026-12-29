"""game.py - the rules of StudyMate (no Flask, no database, just Python).

Shared file: each member edits ONLY their own marked section.
W6: trimester rules use 6 dates (teach, study week, exams); XP and levels removed.
W7: workload_history and weekly_mood_study (Kong's Insights charts), achievements and activity log (Zhi Hui).
"""
from datetime import date, datetime, timedelta   # built-in: dates, date + time, day maths (W6 workload)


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


# W6: other orders the student can pick on the Dashboard. 'smart' = rank_tasks above.
# (key, button text, line that explains the order)
SORTS = (
    ('smart', 'Smart', 'Most important first: priority x how close the deadline is x subject weight. '
                       'Same score: earlier due date first, then the task added first.'),
    ('priority', 'Priority', 'Critical first, then High, Medium, Low. Same priority: earlier due date first.'),
    ('due', 'Due date', 'Earliest due date first. Same date: higher priority first.'),
    ('subject', 'Subject', 'Grouped by subject code (A to Z). Same subject: earlier due date first.'),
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
        return sorted(tasks, key=lambda t: (t['subject_code'], t['due'], t['id']))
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


# ---------- [OWNER: Zhi Hui] MMU trimester (W4; W6: 6 dates) ----------
# The student picks a term or types the dates on Profile, so nothing here goes out of date
# when MMU changes its calendar.
# `t` = {'teach_start', 'teach_end', 'study_start', 'study_end', 'exam_start', 'exam_end'}, all date
# objects (app.py builds it). Days between these ranges (if any) count as a break.
# W6: the study week is optional. No study week = study_start and study_end are None, and teaching
# goes straight to exams.


def teaching_weeks(t):
    """14 for a normal MMU trimester. A part week at the end counts as a week."""
    return ((t['teach_end'] - t['teach_start']).days + 7) // 7


def week_number(start, day):
    """Week 1 = days 0-6, Week 2 = days 7-13 ...  (// = whole-number division)."""
    return (day - start).days // 7 + 1


def check_trimester(t):
    """'' if the dates are in the right order, otherwise the message to show."""
    if not t['teach_start'] < t['teach_end']:
        return 'Teaching must end after Week 1 starts.'
    if t['study_start'] is None:                     # W6: no study week
        if not t['teach_end'] < t['exam_start']:
            return 'Exams must start after teaching ends.'
    elif not t['teach_end'] < t['study_start']:
        return 'The study week must start after teaching ends.'
    elif not t['study_start'] <= t['study_end']:
        return 'The study week cannot end before it starts.'
    elif not t['study_end'] < t['exam_start']:
        return 'Exams must start after the study week ends.'
    if not t['exam_start'] <= t['exam_end']:
        return 'Exams cannot end before they start.'
    return ''


def trimester_phase(t, day):
    """Which part of the trimester `day` is in: before / teaching / study / break / exam / ended."""
    if day < t['teach_start']:
        return 'before'
    if day <= t['teach_end']:
        return 'teaching'
    if t['study_start'] and t['study_start'] <= day <= t['study_end']:   # W6: skipped when there is no study week
        return 'study'
    if day < t['exam_start']:
        return 'break'
    return 'exam' if day <= t['exam_end'] else 'ended'


PHASE_LABELS = {'study': 'Study week', 'break': 'Break', 'exam': 'Final exams', 'ended': 'Trimester ended'}


def trimester_status(t, today):
    """Where today is in the trimester. None if no dates are saved."""
    if t is None:
        return None
    weeks = teaching_weeks(t)
    phase = trimester_phase(t, today)
    if phase == 'before':
        days = (t['teach_start'] - today).days
        return {'label': f"Trimester starts in {days} day{'s' if days != 1 else ''}", 'percent': 0,
                'phase': phase, 'weeks': weeks}
    if phase == 'teaching':
        week = week_number(t['teach_start'], today)
        return {'label': f"Week {week} of {weeks}", 'percent': week / weeks * 100,
                'phase': phase, 'week': week, 'weeks': weeks}
    return {'label': PHASE_LABELS[phase], 'percent': 100, 'phase': phase, 'weeks': weeks}


# ---------- [OWNER: Zhi Hui] achievements (W7) ----------
# Study milestones, no XP. Nothing is saved: they are worked out each time from the finished tasks
# (all trimesters) and the journal days.
EARLY_DAYS = 3               # finished this many days before the due date = early

# (key, icon, title, what to do, how many are needed)
ACHIEVEMENTS = (
    ('first', '🌱', 'First step', 'Finish your first task.', 1),
    ('tasks5', '✅', 'Getting going', 'Finish 5 tasks.', 5),
    ('tasks20', '🏅', 'Steady worker', 'Finish 20 tasks.', 20),
    ('tasks50', '🏆', 'Task master', 'Finish 50 tasks.', 50),
    ('week5', '📅', 'Weekly goal', 'Finish 5 tasks in one week (Monday to Sunday).', 5),
    ('early', '⏰', 'Early finisher', f'Finish a task {EARLY_DAYS} or more days before it is due.', 1),
    ('streak7', '📓', 'Journal streak', 'Write your journal 7 days in a row.', 7),
)


def week_start(day):
    """The Monday of the week `day` is in (weekday(): Monday = 0)."""
    return day - timedelta(days=day.weekday())


def journal_runs(journal_days, today):
    """(longest run, current run) of journal days in a row. `journal_days` = ISO dates.
    The current run may end today or yesterday, so it is not lost before today's entry is written."""
    longest, run, before = 0, 0, None
    for day in sorted(date.fromisoformat(d) for d in journal_days):
        run = run + 1 if before and (day - before).days == 1 else 1
        longest, before = max(longest, run), day
    return longest, run if before and (today - before).days <= 1 else 0


def achievements(tasks, journal_days, today):
    """Every achievement with how far the student is. `tasks` = finished tasks with due and finished_on.
    Each row: key, icon, title, text, need, have, done, percent."""
    finished = [date.fromisoformat(t['finished_on']) for t in tasks if t['finished_on']]
    per_week = {}                                    # {Monday: tasks finished that week}
    for day in finished:
        per_week[week_start(day)] = per_week.get(week_start(day), 0) + 1
    early = sum(1 for t in tasks if t['finished_on']
                and (date.fromisoformat(t['due']) - date.fromisoformat(t['finished_on'])).days >= EARLY_DAYS)
    longest, current = journal_runs(journal_days, today)

    best = {'week5': max(per_week.values(), default=0), 'early': early, 'streak7': longest}
    now = {'week5': per_week.get(week_start(today), 0), 'early': early, 'streak7': current}
    rows = []
    for key, icon, title, text, need in ACHIEVEMENTS:
        done = best.get(key, len(finished)) >= need  # reached once = stays unlocked
        have = need if done else now.get(key, len(finished))   # locked: show where the student is now
        rows.append({'key': key, 'icon': icon, 'title': title, 'text': text, 'need': need, 'have': have,
                     'done': done, 'percent': have / need * 100})
    return rows


# ---------- [OWNER: Zhi Hui] activity log (W7) ----------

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
