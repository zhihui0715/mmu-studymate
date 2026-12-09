"""routes/dashboard.py - the Dashboard page.                     [OWNER: Kong Fu Sheng]

W3: page shell: greeting, the four task counters (Tan's list_tasks) and the study hours card
    (journal hours = what you studied, task est_hours = what your tasks need).
W4: today's top 3 tasks, ranked by game.task_score (priority x urgency x subject weight),
    and the trimester box (Zhi Hui's templates/_trimester.html, the same box as on Profile).
After W4 feedback: Top 5 focus (overdue tasks left out), then 3 sections (Overdue,
    Due today, Upcoming). Each section shows 5 tasks and a "Show all" link (?show=overdue).
    Ties are broken by a fixed rule: see game.rank_tasks.
W5: exam-period weighting (game.stage_multiplier) and a reminder when today's journal is missing.
Later: weekly workload (W6).
This page only READS data, it never changes it.
"""
from datetime import datetime, timedelta         # built-in: the current hour, day maths

from flask import Blueprint, g, render_template, request

import database
import game
from helpers import describe_all, login_required

bp = Blueprint('dashboard', __name__)            # page names start with 'dashboard.'

TOP_N = 5                                        # tasks in "Top 5 focus"
SECTION_SIZE = 5                                 # tasks a section shows before "Show all"


@bp.route('/dashboard')
@login_required
def dashboard():
    tasks = describe_all(database.list_tasks(g.user['id']))   # W4: adds label/overdue for the top 3 rows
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

    # After W4 feedback: rank once, then split. Overdue tasks get their own section, not the top 5.
    stage = game.stage_multiplier(g.user['trimester'], g.today)   # W5: exams count more near the end
    ranked = game.rank_tasks(open_tasks, g.today, stage)
    top = [t for t in ranked if days(t) >= 0][:TOP_N]
    show = request.args.get('show', '')          # which section is opened with "Show all"
    sections = []
    # (key, title, note shown under the title, which tasks go in)
    for key, title, note, rule in [
        ('overdue', 'Overdue', 'Past the due date. Kept out of Top 5 so old tasks do not push '
                               "today's work off the list. Finish them or delete the ones you no longer need.",
         lambda d: d < 0),
        ('today', 'Due today', 'Due before midnight. These need your attention first.', lambda d: d == 0),
        ('upcoming', 'Upcoming', 'Due tomorrow or later, most important first.', lambda d: d > 0)]:
        tasks_in = [t for t in ranked if rule(days(t))]
        sections.append({'key': key, 'title': title, 'note': note, 'total': len(tasks_in),
                         'tasks': tasks_in if show == key else tasks_in[:SECTION_SIZE]})

    hour = datetime.now().hour
    greeting = 'Good morning' if hour < 12 else 'Good afternoon' if hour < 18 else 'Good evening'
    return render_template('dashboard.html', greeting=greeting, stats=stats, hours=hours,
                           top=top, sections=sections, show=show, section_size=SECTION_SIZE, stage=stage,
                           show_journal_reminder=not database.has_journal_entry(g.user['id'], g.today.isoformat()),
                           trimester=game.trimester_status(g.user['trimester'], g.today))   # W4: None if no dates saved
