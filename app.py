"""app.py - the starting point of StudyMate.                [OWNER: Zhi Hui]

W2: sections 1-3, load_user() with g.today and g.user only, inject_globals() with user and nav_tabs.
W3: three new menu tabs (Dashboard, Tasks, Profile).
W4: load_user() also loads the trimester dates into g.user['trimester'].
    After W4 feedback: 4 dates typed by the student instead of 1 (see database.trimester_dates).
W5: fx and week_of in inject_globals().
W6: load_user() reads the current trimester (user_terms, 6 dates); XP bar removed.
W7: three new menu tabs (Calendar, Insights, Achievements).
W8: Planner, Groups and Activity log tabs with icons; .env file (team Gmail for the email code); theme colour;
    right column; waiting group invitations.
Run:  python -m flask run --debug
"""
import os                                   # built-in: file paths + environment variables
from datetime import date                   # built-in: today's date

from dotenv import load_dotenv              # third-party: reads the .env file (secrets, never on GitHub)
from flask import Flask, g, session         # third-party: app, per-request storage, login cookie

import database                             # project file
from data import MMU_LINKS, TERM_DATES, THEMES   # project file (W6, W8)
import rules                                # project file (top bar trimester chip)
from helpers import current_term_id, describe_all, parse_date, week_of   # project file
from routes import ALL_BLUEPRINTS           # project file


# ---------- 1. the app and its settings ----------

HERE = os.path.dirname(os.path.abspath(__file__))   # full path of the project folder
load_dotenv(os.path.join(HERE, '.env'))             # no .env file = nothing happens

app = Flask(__name__, instance_path=os.path.join(HERE, 'instance'))   # instance/ holds the database

app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY') or 'dev-only-change-me',  # signs the login cookie (签名)
    DATABASE=os.path.join(app.instance_path, 'studymate.db'),       # full path to the SQLite file
    SESSION_COOKIE_SAMESITE='Lax',                                  # blocks cross-site form attacks (CSRF)
)


# ---------- 2. the database ----------

app.add_template_filter(rules.day_label, 'nice_date')      # {{ task.due|nice_date }} -> 8 Dec 2026
database.init_app(app)                      # creates instance/studymate.db and all tables if missing


# ---------- 3. the pages ----------

for blueprint in ALL_BLUEPRINTS:
    app.register_blueprint(blueprint)       # plug each member's routes into the app

# Left menu: (page name, label, icon in static/img/icons.svg). Each inner list is one group, with a line
# between the groups. Add a line only when the page exists.
NAV_TABS = [
    [
        ('dashboard.dashboard', 'Dashboard', 'dashboard'),            # Kong (W3)
        ('tasks.tasks', 'Tasks', 'tasks'),                            # Tan (W3)
        ('planner.planner', 'Planner', 'planner'),                    # Kong (W8)
        ('calendar.calendar', 'Calendar', 'calendar'),               # Tan (W7)
        ('subjects.subjects', 'Subjects', 'subjects'),                # Tan
    ],
    [
        ('journal.journal', 'Journal', 'journal'),                    # Kong
        ('insights.insights', 'Insights', 'insights'),               # Kong (W7)
        ('achievements.achievements', 'Achievements', 'achievements'),   # Zhi Hui (W7)
        ('activity.activity', 'Activity log', 'activity'),            # Zhi Hui (W7)
    ],
    [
        ('groups.groups', 'Groups', 'groups'),                        # Zhi Hui (W8)
        ('account.profile', 'Profile', 'profile'),                    # Zhi Hui (W3)
    ],
]


# ---------- 4. before every request ----------

@app.before_request                         # runs before EVERY page
def load_user():
    g.today = date.today()
    g.user = None                           # default: nobody logged in
    user_id = session.get('uid')            # the id saved at login, or None
    if user_id:
        user = database.get_user(user_id)
        if user is None:                    # account was deleted: forget the old login
            session.clear()
        else:
            # W4/W6: the current trimester, its 6 dates as real dates (or None), so pages can count weeks
            term = database.current_term(user_id)
            if term:
                term.update({f: parse_date(term[f]) for f in TERM_DATES})
            user['trimester'] = term
            user['invites'] = len(database.list_invites(user_id))   # red number on the Groups tab
            g.user = user


def side_column():
    """The right column of every page: the next 3 deadlines, tasks finished this week and the journal streak."""
    user_id = g.user['id']
    open_tasks = [t for t in database.list_tasks(user_id, current_term_id()) if t['status'] != 'done']   # by due date
    week = rules.week_summary(database.finished_tasks(user_id), database.journal_days(user_id), g.today)
    return {'next': describe_all(open_tasks[:3]), 'week': week}


@app.context_processor                      # values every template can use
def inject_globals():
    user = g.get('user')
    # After W4 feedback: the top bar chip shows "Week 5 of 14" (None if no trimester dates saved)
    tri_now = rules.trimester_status(user['trimester'], g.today) if user else None
    return {'user': user, 'nav_tabs': NAV_TABS, 'trimester_now': tri_now,
            'theme': THEMES[user['theme'] if user else 'bee'],     # W8: (name, colour, text colour)
            'side': side_column() if user else None,     # W8: right column
            'fx': session.pop('fx', None),          # W5: fireworks / chime request, shown once
            'week_of': week_of,                     # W5: Tan's week tag on task cards
            'mmu_links': MMU_LINKS}                 # W6: official MMU calendar and programme structure pages


@app.errorhandler(OverflowError)            # an id in the address that is too big for SQLite
def too_big(error):
    return 'Not found', 404


# ---------- start the server (always last) ----------

if __name__ == '__main__':
    app.run(debug=True)
