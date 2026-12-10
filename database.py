"""database.py - everything that touches SQLite.

Shared file: each member edits ONLY their own marked section.
Safety rules: every query has "WHERE ... user_id = ?" and every value goes in through a ? placeholder.
Changed a table? Delete instance/studymate.db and run the app again.
"""
import sqlite3                              # built-in: talks to SQLite
from datetime import datetime               # built-in: created / updated time of tasks
from pathlib import Path                    # built-in: folders and files

import click                                # third-party (comes with Flask): terminal commands
from flask import current_app, g            # current_app = running app, g = storage for one request

from data import DEFAULT_SUBJECTS           # project file (Tan)


# ---------- the tables ----------
SCHEMA = """
-- ===== [OWNER: Zhi Hui] users =====
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,                        -- never the real password
    course          TEXT NOT NULL DEFAULT 'Foundation in Computing and Informatics',
    sound_on        INTEGER NOT NULL DEFAULT 1,           -- W5: Sound button (1 = on)
    xp              INTEGER NOT NULL DEFAULT 0,           -- W5: XP inside the current level
    level           INTEGER NOT NULL DEFAULT 1,           -- W5
    xp_today        INTEGER NOT NULL DEFAULT 0,           -- W5: XP earned today (daily cap)
    xp_today_date   TEXT NOT NULL DEFAULT ''              -- W5: the day xp_today belongs to
);

-- ===== [OWNER: Tan Yu Zhe] subjects and tasks =====
CREATE TABLE IF NOT EXISTS subjects (
    id        INTEGER PRIMARY KEY,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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
    xp_given     INTEGER NOT NULL DEFAULT 0,
    est_hours    REAL NOT NULL DEFAULT 0 CHECK (est_hours >= 0),  -- read by Kong's planner
    created_at   TEXT NOT NULL DEFAULT '',                  -- after W4 feedback: e.g. 2026-12-08 14:20
    updated_at   TEXT NOT NULL DEFAULT ''                   -- changes on every edit and column move
);

-- ===== [OWNER: Zhi Hui] trimester (W4, changed after W4 feedback) =====
-- The student's own trimester dates, typed on Profile. One row per user (PRIMARY KEY).
CREATE TABLE IF NOT EXISTS trimester_dates (
    user_id     INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    start       TEXT NOT NULL,                            -- first day of Week 1, e.g. 2026-11-09
    teach_end   TEXT NOT NULL,                            -- last day of teaching, e.g. 2027-02-14
    exam_start  TEXT NOT NULL,                            -- first day of final exams
    exam_end    TEXT NOT NULL                             -- last day of final exams
);

-- ===== [OWNER: Zhi Hui] XP log (W5) =====
-- One row per student per day they earned XP. The weekly friends leaderboard (W8) adds these up.
CREATE TABLE IF NOT EXISTS xp_log (
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    day      TEXT NOT NULL,
    xp       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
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
    """Saves a new account (plus its default subjects). Returns the new user id."""
    db = get_db()
    cursor = db.execute(
        'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)', (name, email, password_hash)
    )
    user_id = cursor.lastrowid
    # [OWNER: Tan Yu Zhe] every new account starts with the 14 MMU subjects
    db.executemany(
        'INSERT INTO subjects (user_id, code, name, lecturer, weight, color) VALUES (?, ?, ?, ?, ?, ?)',
        [(user_id, *subject) for subject in DEFAULT_SUBJECTS],
    )
    db.commit()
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

# W5: the only columns these two functions may change. Fixed lists keep column names out of user input.
SETTING_COLUMNS = {'sound_on'}
PROGRESS_COLUMNS = ['xp', 'level', 'xp_today', 'xp_today_date']


def update_setting(user_id, column, value):                     # W5: the Sound button
    if column not in SETTING_COLUMNS:
        raise ValueError(f'Not a setting: {column}')
    db = get_db()
    db.execute(f'UPDATE users SET {column} = ? WHERE id = ?', (value, user_id))   # column comes from the list
    db.commit()


def save_progress(user):                                        # W5
    """Saves the XP and level fields of a user dict (after game.gain_xp changed them)."""
    assignments = ', '.join(f'{column} = ?' for column in PROGRESS_COLUMNS)
    values = [user[column] for column in PROGRESS_COLUMNS]
    db = get_db()
    db.execute(f'UPDATE users SET {assignments} WHERE id = ?', (*values, user['id']))
    db.commit()


def delete_user(user_id):                                       # W5: Delete account
    """Deletes the account. ON DELETE CASCADE also deletes its subjects, tasks, journal,
    trimester dates and XP log (it works because get_db() turns on PRAGMA foreign_keys)."""
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()


# ---------- [OWNER: Zhi Hui] trimester (W4, changed after W4 feedback) ----------

TRIMESTER_FIELDS = ('start', 'teach_end', 'exam_start', 'exam_end')


def get_trimester_dates(user_id):
    """The 4 saved dates as text ({'start': '2026-11-09', ...}), or None if not set."""
    return _one('SELECT start, teach_end, exam_start, exam_end FROM trimester_dates WHERE user_id = ?',
                (user_id,))


def set_trimester_dates(user_id, dates):
    """Adds the 4 dates, or replaces the old ones (ON CONFLICT = the user already has a row)."""
    db = get_db()
    db.execute(
        'INSERT INTO trimester_dates (user_id, start, teach_end, exam_start, exam_end) VALUES (?, ?, ?, ?, ?) '
        'ON CONFLICT(user_id) DO UPDATE SET start = excluded.start, teach_end = excluded.teach_end, '
        'exam_start = excluded.exam_start, exam_end = excluded.exam_end',
        (user_id, *[dates[f] for f in TRIMESTER_FIELDS]))
    db.commit()


def clear_trimester_dates(user_id):
    """All 4 boxes empty = turn trimester tracking off."""
    db = get_db()
    db.execute('DELETE FROM trimester_dates WHERE user_id = ?', (user_id,))
    db.commit()

# ---------- [OWNER: Zhi Hui] XP log (W5) ----------

def log_xp(user_id, day, amount):
    """Adds `amount` to the student's XP for `day`. Amount 0 still marks the day as active."""
    db = get_db()
    db.execute(
        'INSERT INTO xp_log (user_id, day, xp) VALUES (?, ?, ?) '
        'ON CONFLICT(user_id, day) DO UPDATE SET xp = xp + excluded.xp',
        (user_id, day, amount),
    )
    db.commit()
    
# ---------- [OWNER: Tan Yu Zhe] subjects ----------

def list_subjects(user_id):
    return _all('SELECT * FROM subjects WHERE user_id = ? ORDER BY id', (user_id,))


def get_subject(user_id, subject_id):
    return _one('SELECT * FROM subjects WHERE id = ? AND user_id = ?', (subject_id, user_id))


def add_subject(user_id, code, name, lecturer, weight, color):
    db = get_db()
    db.execute(
        'INSERT INTO subjects (user_id, code, name, lecturer, weight, color) VALUES (?, ?, ?, ?, ?, ?)',
        (user_id, code, name, lecturer, weight, color),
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


def list_tasks(user_id):
    return _all(_TASK_SELECT + ' WHERE t.user_id = ? ORDER BY t.due, t.id', (user_id,))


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


def set_task_status(user_id, task_id, status, finished_on='', xp_given=None):   # W4: kanban moves
    """Moves a task to 'todo' / 'prog' / 'done'. finished_on is only filled for 'done',
    so moving a card back out of Completed clears the date again.
    W5: xp_given=1 marks the task's XP as paid (None = leave it as it is)."""
    db = get_db()
    db.execute('UPDATE tasks SET status = ?, finished_on = ?, updated_at = ? WHERE id = ? AND user_id = ?',
               (status, finished_on, _now(), task_id, user_id))
    if xp_given is not None:
        db.execute('UPDATE tasks SET xp_given = ? WHERE id = ? AND user_id = ?', (xp_given, task_id, user_id))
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
