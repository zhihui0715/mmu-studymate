"""routes/achievements.py - the Achievements page.               [OWNER: Zhi Hui]

W7: study milestones (game.ACHIEVEMENTS), no XP. A locked one shows how far the student is.
This page only READS data. Nothing is saved: the tasks and journal days decide what is unlocked.
"""
from flask import Blueprint, g, render_template

import database
import game
from helpers import login_required

bp = Blueprint('achievements', __name__)         # page names start with 'achievements.'


@bp.route('/achievements')
@login_required
def achievements():
    rows = game.achievements(database.finished_tasks(g.user['id']), database.journal_days(g.user['id']), g.today)
    return render_template('achievements.html', unlocked=[a for a in rows if a['done']],
                           locked=[a for a in rows if not a['done']])
