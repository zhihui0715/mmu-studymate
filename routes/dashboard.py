"""routes/dashboard.py - the Dashboard page [OWNER: Kong Fu Sheng] and the Calendar page [OWNER: Tan Yu Zhe]

W3: page shell: greeting, the four task counters (Tan's list_tasks) and the study hours card
    (journal hours = what you studied, task est_hours = what your tasks need).
W4: today's top 3 tasks, ranked by game.task_score (priority x urgency x subject weight),
    and the trimester box (Zhi Hui's templates/_trimester.html, the same box as on Profile).
After W4 feedback: Top 5 focus (overdue tasks left out), then 3 sections (Overdue,
    Due today, Upcoming). Each section shows 5 tasks and a "Show all" link (?show=overdue).
    Ties are broken by a fixed rule: see game.rank_tasks.
W5: exam-period weighting (game.stage_multiplier) and a reminder when today's journal is missing.
W6 (supervisor feedback): Top 5 focus removed; only the 3 sections, each task shows its priority and
    the page explains the order. Tasks of the current trimester only. A "finish setting up" card for
    new students (trimester first, then subjects). Sort buttons: Smart / Priority / Due date / Subject
    (?sort=, see game.SORTS). Weekly workload: High / Moderate / Low against your own usual week
    (game.weekly_workload, proposal section 6.11).
W7: the Smart score is shown beside each task when Smart sort is on (Kong). Calendar page: a month with
    deadline dots, click a day to see its tasks (Tan).
These pages only READ data, they never change it.
"""
from calendar import monthrange                  # built-in: how many days a month has (W7)
from datetime import date, datetime, timedelta   # built-in: dates, the current hour, day maths

from flask import Blueprint, g, render_template, request, url_for

import database
import game
from helpers import current_term_id, describe_all, login_required, parse_date

bp = Blueprint('dashboard', __name__)            # page names start with 'dashboard.'

SECTION_SIZE = 5                                 # tasks a section shows before "Show all"


@bp.route('/dashboard')
@login_required
def dashboard():
    tasks = describe_all(database.list_tasks(g.user['id'], current_term_id()))   # W6: this trimester only
    open_tasks = [t for t in tasks if t['status'] != 'done']
    days = lambda t: game.days_until(t['due'], g.today)    # a tiny function: days until this task is due

    # The four number cards
    stats = {
        'today': sum(1 for t in open_tasks if days(t) == 0),
        'upcoming': sum(1 for t in open_tasks if days(t) > 0),   # after W4 feedback: same rule as the Upcoming section
        'overdue': sum(1 for t in open_tasks if days(t) < 0),
        'done': sum(1 for t in tasks if t['status'] == 'done'),
    }
    # Study hours: what you did (journal, last 7 days) vs what your tasks need (est_hours, next 7 days)
    week_start = (g.today - timedelta(days=6)).isoformat()
    hours = {
        'studied': database.journal_hours_between(g.user['id'], week_start, g.today.isoformat()),
        'needed': sum(t['est_hours'] for t in open_tasks if 0 <= days(t) <= 7),
    }

    # Sort once, then split into the 3 sections (the order inside each section is the sort order).
    stage = game.stage_multiplier(g.user['trimester'], g.today)   # W5: exams count more near the end
    sort = request.args.get('sort', 'smart')     # W6: the sort button the student picked
    if sort not in game.SORT_KEYS:
        sort = 'smart'                           # unknown value in the address bar: use the default
    ranked = game.sort_tasks(open_tasks, sort, g.today, stage)
    if sort == 'smart':                          # W7: show the number that decides the order
        for t in ranked:
            t['score'] = game.task_score(t, g.today, stage)

    # W6: weekly workload. All tasks go in (done ones show what the past weeks looked like).
    workload = game.weekly_workload(tasks, g.today, stage)
    usual = workload['average'] or game.DEFAULT_BASELINE
    workload['percent'] = min(100, workload['score'] / (usual * 2) * 100)   # the bar is full at 2x your usual
    show = request.args.get('show', '')          # which section is opened with "Show all"
    sections = []
    # (key, title, note shown under the title, which tasks go in)
    for key, title, note, rule in [
        ('overdue', 'Overdue', 'Past the due date. Finish them or delete the ones you no longer need.',
         lambda d: d < 0),
        ('today', 'Due today', 'Due before midnight. These need your attention first.', lambda d: d == 0),
        ('upcoming', 'Upcoming', 'Due tomorrow or later.', lambda d: d > 0)]:
        tasks_in = [t for t in ranked if rule(days(t))]
        sections.append({'key': key, 'title': title, 'note': note, 'total': len(tasks_in),
                         'tasks': tasks_in if show == key else tasks_in[:SECTION_SIZE]})

    # W6: what the student still has to set up (trimester first, then its subjects), '' when done.
    # 'next' = the current trimester has ended: time to start the next one on Profile.
    if g.user['trimester'] is None:
        setup = 'trimester'
    elif g.today > g.user['trimester']['exam_end']:
        setup = 'next'
    elif not database.list_subjects(g.user['id'], current_term_id()):
        setup = 'subjects'
    else:
        setup = ''

    hour = datetime.now().hour
    greeting = 'Good morning' if hour < 12 else 'Good afternoon' if hour < 18 else 'Good evening'
    return render_template('dashboard.html', greeting=greeting, stats=stats, hours=hours,
                           sections=sections, show=show, section_size=SECTION_SIZE, stage=stage, setup=setup,
                           sort=sort, sorts=game.SORTS, workload=workload,
                           show_journal_reminder=not database.has_journal_entry(g.user['id'], g.today.isoformat()),
                           trimester=game.trimester_status(g.user['trimester'], g.today))   # W4: None if no dates saved


# ---------- [OWNER: Tan Yu Zhe] calendar (W7) ----------

def month_link(year, month, offset, day):
    """Address of the month `offset` months away (-1 = previous, 1 = next). The chosen day stays chosen."""
    index = year * 12 + (month - 1) + offset     # months counted in one long line, so Dec + 1 = Jan next year
    return url_for('dashboard.calendar', y=index // 12, m=index % 12 + 1, day=day)


@bp.route('/calendar')
@login_required
def calendar():
    """/calendar?y=2026&m=12&day=2026-12-29 : a month with one dot per task, and the chosen day's tasks."""
    selected = parse_date(request.args.get('day')) or g.today
    try:
        first = date(int(request.args.get('y', selected.year)), int(request.args.get('m', selected.month)), 1)
    except (ValueError, OverflowError):          # e.g. m=13 typed in the address bar: use the chosen day's month
        first = selected.replace(day=1)

    tasks = describe_all(database.list_tasks(g.user['id'], current_term_id()))
    due_on = {}                                  # {'2026-12-29': [task, task], ...}
    for t in tasks:
        due_on.setdefault(t['due'], []).append(t)

    cells = []
    for number in range(1, monthrange(first.year, first.month)[1] + 1):
        iso = first.replace(day=number).isoformat()
        cells.append({'number': number, 'iso': iso, 'tasks': due_on.get(iso, []),
                      'today': iso == g.today.isoformat(), 'selected': iso == selected.isoformat()})
    day = selected.isoformat()
    return render_template('calendar.html', first=first, cells=cells, selected=selected,
                           blanks=first.weekday(),           # empty boxes before day 1 (weeks start on Monday)
                           day_tasks=due_on.get(day, []),
                           prev_link=month_link(first.year, first.month, -1, day),
                           next_link=month_link(first.year, first.month, 1, day),
                           today_link=url_for('dashboard.calendar', day=g.today.isoformat()))
