"""database.py - everything that touches SQLite.

Shared file: each member edits ONLY their own marked section.
Safety rules: every query has "WHERE ... user_id = ?" and every value goes in through a ? placeholder.
Changed a table? Delete instance/studymate.db and run the app again.
W6: XP removed (users columns, xp_log); trimester_dates became user_terms (the MMU term the student types,
    their Foundation trimester 1-3 and 6 dates, one row per trimester; the newest row is the current one);
    subjects belong to one trimester (term_id); new accounts start with no subjects.
W7: activity_log table (logins and task actions), finished_tasks and journal_days (achievements), journal_since (Insights).
"""
import sqlite3                              # built-in: talks to SQLite
from datetime import datetime               # built-in: created / updated time of tasks
from pathlib import Path                    # built-in: folders and files

import click                                # third-party (comes with Flask): terminal commands
from flask import current_app, g            # current_app = running app, g = storage for one request

from data import TERM_DATES                 # project file (Zhi Hui, W6)


# ---------- the tables ----------
SCHEMA = """
-- ===== [OWNER: Zhi Hui] users =====
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,                        -- never the real password
    course          TEXT NOT NULL DEFAULT 'Foundation in Computing and Informatics',
    sound_on        INTEGER NOT NULL DEFAULT 1            -- W5: Sound button (1 = on)
);

-- ===== [OWNER: Zhi Hui] trimesters (W4; W6: 6 dates and one row per trimester) =====
-- The student's own trimesters, typed on Profile. One at a time: the newest row is the current trimester,
-- older rows are past trimesters (kept for history). A new one is added after the current one has ended.
CREATE TABLE IF NOT EXISTS user_terms (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,                           -- the MMU term, typed by the student, e.g. 2710
    foundation   INTEGER NOT NULL CHECK (foundation BETWEEN 1 AND 3),   -- Foundation trimester 1, 2 or 3
    teach_start  TEXT NOT NULL,                           -- first day of Week 1, e.g. 2026-11-09
    teach_end    TEXT NOT NULL,                           -- last day of teaching
    study_start  TEXT NOT NULL,                           -- study week ('' = no study week, W6)
    study_end    TEXT NOT NULL,
    exam_start   TEXT NOT NULL,                           -- final exams
    exam_end     TEXT NOT NULL
);

-- ===== [OWNER: Zhi Hui] activity log (W7: logins and task actions) =====
CREATE TABLE IF NOT EXISTS activity_log (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action      TEXT NOT NULL,                            -- e.g. Logged in, Completed: Lab report
    created_at  TEXT NOT NULL                             -- e.g. 2026-12-29 14:32
);

-- ===== [OWNER: Tan Yu Zhe] subjects and tasks =====
CREATE TABLE IF NOT EXISTS subjects (
    id        INTEGER PRIMARY KEY,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    term_id   INTEGER NOT NULL REFERENCES user_terms(id) ON DELETE CASCADE,   -- W6: which trimester
    code      TEXT NOT NULL,
    name      TEXT NOT NULL,
    lecturer  TEXT NOT NULL DEFAULT 'Lecturer',
    weight    REAL NOT NULL DEFAULT 1,                      -- used by Kong's workload score
    color     TEXT NOT NULL DEFAULT '#9BE15D'
);

CREATE TABLE IF NOT EXISTS tasks (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject_id   INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    type         TEXT NOT NULL,
    due          TEXT NOT NULL,                             -- e.g. 2026-12-05
    priority     TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'prog', 'done')),
    finished_on  TEXT NOT NULL DEFAULT '',
    est_hours    REAL NOT NULL DEFAULT 0 CHECK (est_hours >= 0),  -- read by Kong's planner
    created_at   TEXT NOT NULL DEFAULT '',                  -- after W4 feedback: e.g. 2026-12-08 14:20
    updated_at   TEXT NOT NULL DEFAULT ''                   -- changes on every edit and column move
);

-- ===== [OWNER: Kong Fu Sheng] journal =====
CREATE TABLE IF NOT EXISTS journal (
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    day       TEXT NOT NULL,
    mood      INTEGER NOT NULL CHECK (mood BETWEEN 1 AND 5),
    went_well TEXT NOT NULL DEFAULT '',
    improve   TEXT NOT NULL DEFAULT '',
    hours     REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)                              -- one entry per user per day
);
"""


# ---------- [OWNER: Zhi Hui] set-up ----------

def get_db():
    """One connection per request, opened on first use."""
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row                     # rows act like dicts: row['email']
        g.db.execute('PRAGMA foreign_keys = ON')           # needed for ON DELETE CASCADE
    return g.db


def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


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


def _one(sql, params=()):
    """First row as a dict, or None."""
    row = get_db().execute(sql, params).fetchone()
    return dict(row) if row else None


def _all(sql, params=()):
    """Every row as a list of dicts."""
    return [dict(row) for row in get_db().execute(sql, params).fetchall()]


# ---------- [OWNER: Zhi Hui] users ----------

def create_user(name, email, password_hash):
    """Saves a new account. Returns the new user id."""
    db = get_db()
    cursor = db.execute(
        'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)', (name, email, password_hash)
    )
    user_id = cursor.lastrowid
    db.commit()                                 # W6: no default subjects; the student picks them per trimester
    return user_id


def get_user(user_id):
    return _one('SELECT * FROM users WHERE id = ?', (user_id,))


def get_user_by_email(email):
    return _one('SELECT * FROM users WHERE email = ?', (email,))


def update_profile(user_id, name, email, course):     # W3 (semester removed after W4 feedback)
    db = get_db()
    db.execute(
        'UPDATE users SET name = ?, email = ?, course = ? WHERE id = ?',
        (name, email, course, user_id),
    )
    db.commit()


def set_password_hash(user_id, password_hash):                  # W3: only the hash is ever saved
    db = get_db()
    db.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
    db.commit()


# W5: the only column update_setting may change. A fixed list keeps column names out of user input.
SETTING_COLUMNS = {'sound_on'}


def update_setting(user_id, column, value):                     # W5: the Sound button
    if column not in SETTING_COLUMNS:
        raise ValueError(f'Not a setting: {column}')
    db = get_db()
    db.execute(f'UPDATE users SET {column} = ? WHERE id = ?', (value, user_id))   # column comes from the list
    db.commit()


def delete_user(user_id):                                       # W5: Delete account
    """Deletes the account. ON DELETE CASCADE also deletes its trimesters, subjects, tasks and journal
    (it works because get_db() turns on PRAGMA foreign_keys)."""
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()


# ---------- [OWNER: Zhi Hui] trimesters (W4; W6: user_terms) ----------

def list_terms(user_id):
    """All of the student's trimesters, newest first (the first one is the current one)."""
    return _all('SELECT * FROM user_terms WHERE user_id = ? ORDER BY id DESC', (user_id,))


def get_term(user_id, term_id):
    """One trimester, only if it is yours (AND user_id = ?)."""
    return _one('SELECT * FROM user_terms WHERE id = ? AND user_id = ?', (term_id, user_id))


def current_term(user_id):
    """The current trimester = the newest one. None when the student has no trimester yet."""
    return _one('SELECT * FROM user_terms WHERE user_id = ? ORDER BY id DESC LIMIT 1', (user_id,))


def add_term(user_id, name, foundation, dates):
    """Saves a new trimester and returns its id. `dates` = {'teach_start': '2026-11-09', ...} (the 6 TERM_DATES)."""
    db = get_db()
    cursor = db.execute(
        f'INSERT INTO user_terms (user_id, name, foundation, {", ".join(TERM_DATES)}) '
        'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (user_id, name, foundation, *[dates[f] for f in TERM_DATES]))   # column names come from TERM_DATES only
    db.commit()
    return cursor.lastrowid


def update_term(user_id, term_id, name, foundation, dates):
    """Changes one trimester. AND user_id = ? means only your own."""
    assignments = ', '.join(f'{f} = ?' for f in TERM_DATES)       # column names come from TERM_DATES only
    db = get_db()
    db.execute(f'UPDATE user_terms SET name = ?, foundation = ?, {assignments} WHERE id = ? AND user_id = ?',
               (name, foundation, *[dates[f] for f in TERM_DATES], term_id, user_id))
    db.commit()


def delete_term(user_id, term_id):
    """Deletes one trimester. ON DELETE CASCADE also deletes its subjects and their tasks.
    The one before it becomes current again."""
    db = get_db()
    db.execute('DELETE FROM user_terms WHERE id = ? AND user_id = ?', (term_id, user_id))
    db.commit()


# ---------- [OWNER: Zhi Hui] activity log and achievements (W7) ----------

def log_activity(user_id, action):
    """Saves one line of the student's history with the time it happened."""
    db = get_db()
    db.execute('INSERT INTO activity_log (user_id, action, created_at) VALUES (?, ?, ?)', (user_id, action, _now()))
    db.commit()


def list_activity(user_id, limit=100):
    """Your own latest activity, newest first."""
    return _all('SELECT * FROM activity_log WHERE user_id = ? ORDER BY id DESC LIMIT ?', (user_id, limit))


def finished_tasks(user_id):
    """Due and finished dates of every completed task, all trimesters (achievements count them all)."""
    return _all("SELECT due, finished_on FROM tasks WHERE user_id = ? AND status = 'done'", (user_id,))


def journal_days(user_id):
    """The dates that have a journal entry, e.g. ['2026-12-20', '2026-12-21']."""
    return [row['day'] for row in _all('SELECT day FROM journal WHERE user_id = ? ORDER BY day', (user_id,))]


# ---------- [OWNER: Tan Yu Zhe] subjects ----------

def list_subjects(user_id, term_id):
    """W6: only the subjects of one trimester."""
    return _all('SELECT * FROM subjects WHERE user_id = ? AND term_id = ? ORDER BY id', (user_id, term_id))


def get_subject(user_id, subject_id):
    return _one('SELECT * FROM subjects WHERE id = ? AND user_id = ?', (subject_id, user_id))


def add_subject(user_id, term_id, code, name, lecturer, weight, color):     # W6: term_id
    db = get_db()
    db.execute(
        'INSERT INTO subjects (user_id, term_id, code, name, lecturer, weight, color) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (user_id, term_id, code, name, lecturer, weight, color),
    )
    db.commit()


def update_subject(user_id, subject_id, code, name, lecturer, weight, color):
    """AND user_id = ? means you can only edit your own subjects."""
    db = get_db()
    db.execute(
        'UPDATE subjects SET code = ?, name = ?, lecturer = ?, weight = ?, color = ? WHERE id = ? AND user_id = ?',
        (code, name, lecturer, weight, color, subject_id, user_id),
    )
    db.commit()


def delete_subject(user_id, subject_id):
    """Also deletes the subject's tasks (ON DELETE CASCADE)."""
    db = get_db()
    db.execute('DELETE FROM subjects WHERE id = ? AND user_id = ?', (subject_id, user_id))
    db.commit()


# ---------- [OWNER: Tan Yu Zhe] tasks (W3) ----------

def _now():
    """Local date and time as text, e.g. '2026-12-08 14:20' (after W4 feedback)."""
    return datetime.now().strftime('%Y-%m-%d %H:%M')


# Every task comes back with its subject's code, colour and weight (JOIN), so pages
# and Kong's task_score() do not need a second query.
_TASK_SELECT = """
    SELECT t.*, s.code AS subject_code, s.color AS subject_color, s.weight AS subject_weight
    FROM tasks t JOIN subjects s ON s.id = t.subject_id
"""


def list_tasks(user_id, term_id):
    """W6: only the tasks of one trimester (through their subject), so old trimesters do not show as overdue."""
    return _all(_TASK_SELECT + ' WHERE t.user_id = ? AND s.term_id = ? ORDER BY t.due, t.id', (user_id, term_id))


def get_task(user_id, task_id):
    return _one(_TASK_SELECT + ' WHERE t.id = ? AND t.user_id = ?', (task_id, user_id))


def add_task(user_id, fields):
    """Saves a new task and returns its id. created_at and updated_at both start as now."""
    db = get_db()
    now = _now()
    cursor = db.execute(
        'INSERT INTO tasks (user_id, subject_id, name, description, type, due, priority, est_hours, '
        'created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (user_id, fields['subject_id'], fields['name'], fields['description'],
         fields['type'], fields['due'], fields['priority'], fields['est_hours'], now, now),
    )
    db.commit()
    return cursor.lastrowid


def update_task(user_id, task_id, fields):
    """AND user_id = ? means you can only edit your own tasks."""
    db = get_db()
    db.execute(
        'UPDATE tasks SET subject_id = ?, name = ?, description = ?, type = ?, due = ?, priority = ?, '
        'est_hours = ?, updated_at = ? WHERE id = ? AND user_id = ?',
        (fields['subject_id'], fields['name'], fields['description'], fields['type'],
         fields['due'], fields['priority'], fields['est_hours'], _now(), task_id, user_id),
    )
    db.commit()


def set_task_status(user_id, task_id, status, finished_on=''):      # W4: kanban moves
    """Moves a task to 'todo' / 'prog' / 'done'. finished_on is only filled for 'done',
    so moving a card back out of Completed clears the date again."""
    db = get_db()
    db.execute('UPDATE tasks SET status = ?, finished_on = ?, updated_at = ? WHERE id = ? AND user_id = ?',
               (status, finished_on, _now(), task_id, user_id))
    db.commit()


def delete_task(user_id, task_id):
    db = get_db()
    db.execute('DELETE FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id))
    db.commit()


# ---------- [OWNER: Kong Fu Sheng] journal ----------

def get_journal_entry(user_id, day):
    return _one('SELECT * FROM journal WHERE user_id = ? AND day = ?', (user_id, day))


def recent_journal(user_id, limit=7):
    return _all('SELECT * FROM journal WHERE user_id = ? ORDER BY day DESC LIMIT ?', (user_id, limit))


def has_journal_entry(user_id, day):
    return get_journal_entry(user_id, day) is not None


def journal_hours_between(user_id, start, end):
    """Total study hours logged in the journal from start to end (both days included).
    COALESCE gives 0 instead of nothing when there are no entries yet."""
    row = _one('SELECT COALESCE(SUM(hours), 0) AS total FROM journal '
               'WHERE user_id = ? AND day BETWEEN ? AND ?', (user_id, start, end))
    return row['total']


def journal_since(user_id, since):                              # W7
    """Mood and hours from the day `since` until now, oldest first (Insights charts)."""
    return _all('SELECT day, mood, hours FROM journal WHERE user_id = ? AND day >= ? ORDER BY day', (user_id, since))


def save_journal_entry(user_id, day, mood, went_well, improve, hours):
    """Adds the day's entry, or UPDATES it if that day already has one (ON CONFLICT)."""
    db = get_db()
    db.execute(
        'INSERT INTO journal (user_id, day, mood, went_well, improve, hours) VALUES (?, ?, ?, ?, ?, ?) '
        'ON CONFLICT(user_id, day) DO UPDATE SET mood = excluded.mood, went_well = excluded.went_well, '
        'improve = excluded.improve, hours = excluded.hours',
        (user_id, day, mood, went_well, improve, hours),
    )
    db.commit()


def delete_journal_entry(user_id, day):                         # W5
    """Deletes one day's entry. user_id = ? means you can only delete your own."""
    db = get_db()
    db.execute('DELETE FROM journal WHERE user_id = ? AND day = ?', (user_id, day))
    db.commit()
