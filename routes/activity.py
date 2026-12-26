"""routes/activity.py - the Activity log page.                    [OWNER: Zhi Hui]

W7: your own logins and task actions, grouped by day, newest first. Opened from a button on Profile.
This page only READS the log. The lines are saved where they happen: routes/account.py and routes/tasks.py.
"""
from flask import Blueprint, g, render_template

import database
import game
from helpers import login_required

bp = Blueprint('activity', __name__)             # page names start with 'activity.'


@bp.route('/activity')
@login_required
def activity():
    return render_template('activity.html', days=game.activity_by_day(database.list_activity(g.user['id']), g.today))
