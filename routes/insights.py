"""routes/insights.py - the Insights page.                       [OWNER: Kong Fu Sheng]

W7: workload chart (past 4 weeks, this week and "your usual"), then mood and study hours week by week.
Python works out every number (game.py); static/js/charts.js only draws them with Chart.js.
This page only READS data.
"""
from datetime import timedelta                   # built-in: day maths

from flask import Blueprint, g, render_template

import database
import game
from helpers import current_term_id, login_required

bp = Blueprint('insights', __name__)             # page names start with 'insights.'

ANALYTICS_WEEKS = 6                              # weeks shown in the mood and study hours charts


@bp.route('/analytics')
@login_required
def analytics():
    # Chart 1: the same tasks and stage as the Dashboard workload card, so the numbers match
    tasks = database.list_tasks(g.user['id'], current_term_id())
    stage = game.stage_multiplier(g.user['trimester'], g.today)
    workload = game.weekly_workload(tasks, g.today, stage)
    history = game.workload_history(tasks, g.today, stage)

    # Charts 2 and 3: the journal, week by week
    since = game.week_start(g.today) - timedelta(weeks=ANALYTICS_WEEKS - 1)
    journal = database.journal_since(g.user['id'], since.isoformat())
    weekly = game.weekly_mood_study(journal, g.today, ANALYTICS_WEEKS)
    return render_template('analytics.html', workload=workload, history=history, weekly=weekly,
                           entries=len(journal), high_ratio=game.HIGH_RATIO, low_ratio=game.LOW_RATIO)
