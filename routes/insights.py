"""routes/insights.py - the Insights page.                       [OWNER: Kong Fu Sheng]

W7: workload chart (past 4 weeks, this week and "your usual"), then mood and study hours week by week.
Python works out every number (rules/); static/js/charts.js only draws them with Chart.js.
This page only READS data.
"""
from datetime import timedelta                   # built-in: day maths

from flask import Blueprint, g, render_template

import database
import rules
from helpers import current_term_id, login_required

bp = Blueprint('insights', __name__)             # page names start with 'insights.'

INSIGHTS_WEEKS = 6                               # weeks shown in the mood and study hours charts


@bp.route('/insights')
@login_required
def insights():
    # Chart 1: the same tasks and stage as the Dashboard workload card, so the numbers match
    tasks = database.list_tasks(g.user['id'], current_term_id())
    stage = rules.stage_multiplier(g.user['trimester'], g.today)
    workload = rules.weekly_workload(tasks, g.today, stage)
    history = rules.workload_history(tasks, g.today, stage)

    # Charts 2 and 3: the journal, week by week
    since = rules.week_start(g.today) - timedelta(weeks=INSIGHTS_WEEKS - 1)
    journal = database.journal_since(g.user['id'], since.isoformat())
    weekly = rules.weekly_mood_study(journal, g.today, INSIGHTS_WEEKS)
    # W8: tasks finished per day and per subject, and the mood comparison sentence
    progress = rules.task_progress(tasks, database.list_subjects(g.user['id'], current_term_id()), g.today)
    return render_template('insights.html', progress=progress, insight=rules.mood_insight(journal),
                           high_hours=rules.MOOD_HIGH_HOURS, workload=workload, history=history, weekly=weekly,
                           entries=len(journal), high_ratio=rules.HIGH_RATIO, low_ratio=rules.LOW_RATIO)
