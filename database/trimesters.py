"""database/trimesters.py - the student's own trimesters.   [OWNER: Zhi Hui]"""
from data import TERM_DATES                 # the 6 date names (W6)
from database.connection import _all, _one, get_db

TABLES = """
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
"""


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
