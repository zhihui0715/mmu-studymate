"""hi""""""rules/achievements.py - study milestones and the weekly goal.   [OWNER: Zhi Hui]

No Flask and no database here, just Python.
"""
from datetime import date, timedelta          # built-in: dates, day maths

# Study milestones, no XP. Nothing is saved: they are worked out each time from the finished tasks
# (all trimesters) and the journal days.
EARLY_DAYS = 3               # finished this many days before the due date = early
WEEK_GOAL = 5                # tasks to finish in one week

# (key, icon, title, what to do, how many are needed)
ACHIEVEMENTS = (
    ('first', '🌱', 'First step', 'Finish your first task.', 1),
    ('tasks5', '✅', 'Getting going', 'Finish 5 tasks.', 5),
    ('tasks20', '🏅', 'Steady worker', 'Finish 20 tasks.', 20),
    ('tasks50', '🏆', 'Task master', 'Finish 50 tasks.', 50),
    ('week5', '📅', 'Weekly goal', f'Finish {WEEK_GOAL} tasks in one week (Monday to Sunday).', WEEK_GOAL),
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


def week_summary(tasks, journal_days, today):
    """For the right column: tasks finished since Monday, the weekly goal and the current journal streak."""
    done = sum(1 for t in tasks if t['finished_on'] >= week_start(today).isoformat())
    return {'done': done, 'goal': WEEK_GOAL, 'percent': min(100, done / WEEK_GOAL * 100),
            'streak': journal_runs(journal_days, today)[1]}
