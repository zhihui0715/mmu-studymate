"""routes/planner.py - the study planner.                    [OWNER: Kong Fu Sheng]

Page:  /planner     the suggested study schedule for the next 14 days (?hours=3)

How it connects:
  tasks have est_hours (estimated study time, set on the task form)
    -> the planner spreads those hours over the days before each deadline (rules.plan_study)
"""
from datetime import date                        # built-in: turns '2026-12-29' into a date

from flask import Blueprint, g, render_template, request

import database
import rules
from helpers import current_term_id, login_required, parse_hours

bp = Blueprint('planner', __name__)              # page names start with 'planner.'


@bp.route('/planner')
@login_required
def planner():
    """The suggested study schedule for the next 14 days. The rules are in rules.plan_study()."""
    daily = parse_hours(request.args.get('hours'), rules.MIN_DAILY_HOURS, rules.MAX_DAILY_HOURS)
    daily = daily or rules.DEFAULT_DAILY_HOURS   # empty or out of range: back to the default
    plan = rules.plan_study(database.list_tasks(g.user['id'], current_term_id()), g.today, daily)
    for day in plan['days']:
        day['label'] = date.fromisoformat(day['day']).strftime('%a %d %b')     # e.g. 'Mon 12 Oct'
        day['is_today'] = day['day'] == g.today.isoformat()
    return render_template('planner.html', plan=plan, daily=daily, busy=[d for d in plan['days'] if d['slots']],
                           planned_hours=sum(d['total'] for d in plan['days']))
