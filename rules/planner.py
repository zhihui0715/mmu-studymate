"""rules/planner.py - the study planner.   [OWNER: Kong Fu Sheng]

No Flask and no database here, just Python.
"""
from datetime import timedelta                # built-in: day maths

from rules.workload import days_until

# The planner turns deadlines into a schedule. Each task has est_hours (estimated study time).
# One function, plan_study(), decides which day each task is studied.
DEFAULT_DAILY_HOURS = 3.0   # how many hours the student wants to study per day
MIN_DAILY_HOURS, MAX_DAILY_HOURS = 1.0, 12.0
PLAN_DAYS = 14              # the planner shows the next 14 days


def plan_study(tasks, today, daily_hours=DEFAULT_DAILY_HOURS, horizon=PLAN_DAYS):
    """Suggests which day each open task should be studied. Pure rules: no database, no Flask.

    tasks        list of task dicts with id, name, due, status and est_hours
    daily_hours  the most study hours placed on one day
    horizon      number of days shown, starting today

    Method (earliest deadline first):
      1. Take open tasks with an estimate (est_hours). Tasks with est_hours 0 are listed as 'unplanned'.
      2. Sort by due date. A task that is already late is treated as due today.
      3. Fill days from today up to the due date, at most daily_hours per day. Earlier tasks get the early slots.
      4. Hours that do not fit before the deadline are reported as 'short' (the student must study more per day,
         or the deadline is too tight). Tasks due after the horizon are listed under 'later'.

    Returns a dict:
      days     [{'day': ISO date, 'slots': [{'task', 'hours'}], 'total': hours}] for every day of the horizon
      short    [{'task', 'hours'}] hours that did not fit before the deadline
      later    tasks due after the horizon, with hours left
      unplanned open tasks without an estimate
    """
    free = {(today + timedelta(days=i)).isoformat(): daily_hours for i in range(horizon)}
    placed = {day: [] for day in free}
    short, later, unplanned = [], [], []

    open_tasks = [t for t in tasks if t['status'] != 'done']
    for task in sorted(open_tasks, key=lambda t: (max(t['due'], today.isoformat()), t['id'])):
        left = task['est_hours']      # hours still to place on the schedule
        if left <= 0:
            unplanned.append(task)
            continue
        days_to_due = max(0, days_until(task['due'], today))   # late = due today
        if days_to_due >= horizon:
            later.append({'task': task, 'hours': left})
            continue
        for offset in range(days_to_due + 1):
            if left <= 0:
                break
            day = (today + timedelta(days=offset)).isoformat()
            part = min(left, free[day])
            if part > 0:
                free[day] = round(free[day] - part, 2)
                placed[day].append({'task': task, 'hours': round(part, 2)})
                left = round(left - part, 2)
        if left > 0:
            short.append({'task': task, 'hours': left})

    days = [{'day': day, 'slots': slots, 'total': round(sum(i['hours'] for i in slots), 2)}
            for day, slots in placed.items()]
    return {'days': days, 'short': short, 'later': later, 'unplanned': unplanned}
