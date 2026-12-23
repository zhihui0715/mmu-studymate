"""app.py - the starting point of StudyMate.                [OWNER: Zhi Hui]

W2: sections 1-3, load_user() with g.today and g.user only, inject_globals() with user and nav_tabs.
W3: three new menu tabs (Dashboard, Tasks, Profile).
W4: load_user() also loads the trimester dates into g.user['trimester'].
    After W4 feedback: 4 dates typed by the student instead of 1 (see database.trimester_dates).
W5: fx and week_of in inject_globals().
W6: load_user() reads the current trimester (user_terms, 6 dates); XP bar removed.
W7: three new menu tabs (Calendar, Insights, Achievements).
Run:  python -m flask run --debug
"""
import os                                   # built-in: file paths + environment variables
from datetime import date                   # built-in: today's date

from flask import Flask, g, session         # third-party: app, per-request storage, login cookie

import database                             # project file
from data import MMU_LINKS, TERM_DATES      # project file (W6)
import game                                 # project file (top bar trimester chip)
from helpers import parse_date, week_of     # project file (W4; week_of for Tan's task cards, W5)
from routes import ALL_BLUEPRINTS           # project file


# ---------- 1. the app and its settings ----------

HERE = os.path.dirname(os.path.abspath(__file__))   # full path of the project folder

app = Flask(__name__, instance_path=os.path.join(HERE, 'instance'))   # instance/ holds the database

app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-change-me'),  # signs the login cookie (签名)
    DATABASE=os.path.join(app.instance_path, 'studymate.db'),       # full path to the SQLite file
    SESSION_COOKIE_SAMESITE='Lax',                                  # blocks cross-site form attacks (CSRF)
)


# ---------- 2. the database ----------

database.init_app(app)                      # creates instance/studymate.db and all tables if missing


# ---------- 3. the pages ----------

for blueprint in ALL_BLUEPRINTS:
    app.register_blueprint(blueprint)       # plug each member's routes into the app

# Left menu: (page name, label). Add a line only when the page exists.
NAV_TABS = [
    ('dashboard.dashboard', 'Dashboard'),   # Kong (W3)
    ('tasks.tasks', 'Tasks'),               # Tan (W3)
    ('dashboard.calendar', 'Calendar'),     # Tan (W7)
    ('subjects.subjects', 'Subjects'),      # Tan
    ('journal.journal', 'Journal'),         # Kong
    ('insights.analytics', 'Insights'),     # Kong (W7)
    ('achievements.achievements', 'Achievements'),   # Zhi Hui (W7)
    ('account.profile', 'Profile'),         # Zhi Hui (W3)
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
            g.user = user


@app.context_processor                      # values every template can use
def inject_globals():
    user = g.get('user')
    # After W4 feedback: the top bar chip shows "Week 5 of 14" (None if no trimester dates saved)
    tri_now = game.trimester_status(user['trimester'], g.today) if user else None
    return {'user': user, 'nav_tabs': NAV_TABS, 'trimester_now': tri_now,
            'fx': session.pop('fx', None),          # W5: fireworks / chime request, shown once
            'week_of': week_of,                     # W5: Tan's week tag on task cards
            'mmu_links': MMU_LINKS}                 # W6: official MMU calendar and programme structure pages


# ---------- start the server (always last) ----------

if __name__ == '__main__':
    app.run(debug=True)
