"""database/ - everything that touches SQLite, one file per feature.   [OWNER: Zhi Hui]

Each file has its own table (TABLES) and the functions that save and read it.
This file joins them, so every page still writes database.list_tasks(...), whatever file it is in.
Safety rules: every query has "WHERE ... user_id = ?" and every value goes in through a ? placeholder.
Changed a table? Delete instance/studymate.db and run the app again.
"""
from pathlib import Path                    # built-in: folders and files

import click                                # third-party (comes with Flask): terminal commands

from database import activity, groups, journal, subjects, tasks, trimesters, users
from database.connection import _all, _now, _one, close_db, get_db
# "import *" = take every function of that file
from database.users import *                # Zhi Hui
from database.trimesters import *           # Zhi Hui
from database.activity import *             # Zhi Hui
from database.groups import *               # Zhi Hui
from database.subjects import *             # Tan
from database.tasks import *                # Tan
from database.journal import *              # Kong

# All tables. A table comes after the ones it points to (REFERENCES).
SCHEMA = (users.TABLES + trimesters.TABLES + activity.TABLES + groups.TABLES
          + subjects.TABLES + tasks.TABLES + journal.TABLES)


def init_db():
    get_db().executescript(SCHEMA)


def init_app(app):
    """Called once from app.py: makes instance/, the tables, and `flask init-db`."""
    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    @app.cli.command('init-db')
    def init_db_command():
        init_db()
        click.echo('Database ready.')
