"""database/users.py - accounts and the email code.   [OWNER: Zhi Hui]"""
from database.connection import _one, get_db
from database.groups import leave_group, list_groups

TABLES = """
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,    -- a deleted account's id is never used again
    name            TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,                        -- never the real password
    course          TEXT NOT NULL DEFAULT 'Foundation in Computing and Informatics',
    sound_on        INTEGER NOT NULL DEFAULT 1,           -- W5: Sound button (1 = on)
    theme           TEXT NOT NULL DEFAULT 'bee',          -- W8: a key of data.THEMES
    menu_small      INTEGER NOT NULL DEFAULT 0,           -- W8: 1 = the left menu shows icons only
    -- email verification (W8, routes/verify.py)
    verified        INTEGER NOT NULL DEFAULT 1,           -- 0 = still has to type the emailed code
    code_hash       TEXT NOT NULL DEFAULT '',             -- never the real code
    code_sent_at    TEXT NOT NULL DEFAULT '',             -- when the code was sent, e.g. 2026-12-29T14:32:05
    code_tries      INTEGER NOT NULL DEFAULT 0            -- wrong codes typed so far
);
"""


def create_user(name, email, password_hash, verified=1):
    """Saves a new account. Returns the new user id. verified=0 = the emailed code comes first."""
    db = get_db()
    cursor = db.execute(
        'INSERT INTO users (name, email, password_hash, verified) VALUES (?, ?, ?, ?)',
        (name, email, password_hash, verified)
    )
    user_id = cursor.lastrowid
    db.commit()                                 # W6: no default subjects; the student picks them per trimester
    return user_id


def get_user(user_id):
    return _one('SELECT * FROM users WHERE id = ?', (user_id,))


def get_user_by_email(email):
    return _one('SELECT * FROM users WHERE email = ?', (email,))


def update_profile(user_id, name, course):            # W3 (the email is never changed)
    db = get_db()
    db.execute(
        'UPDATE users SET name = ?, course = ? WHERE id = ?',
        (name, course, user_id),
    )
    db.commit()


def set_password_hash(user_id, password_hash):                  # W3: only the hash is ever saved
    db = get_db()
    db.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
    db.commit()


# W5: the only columns update_setting may change. A fixed list keeps column names out of user input.
SETTING_COLUMNS = {'sound_on', 'theme', 'menu_small'}


def update_setting(user_id, column, value):                     # W5: Sound button, W8: theme and menu
    if column not in SETTING_COLUMNS:
        raise ValueError(f'Not a setting: {column}')
    db = get_db()
    db.execute(f'UPDATE users SET {column} = ? WHERE id = ?', (value, user_id))   # column comes from the list
    db.commit()


def delete_user(user_id):                                       # W5: Delete account
    """Deletes the account. ON DELETE CASCADE also deletes its trimesters, subjects, tasks and journal
    (it works because get_db() turns on PRAGMA foreign_keys)."""
    for group in list_groups(user_id):                          # W8: so no group is left without a leader
        leave_group(group['id'], user_id)
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()


# ---------- email code (W8) ----------

def save_code(user_id, code_hash, sent_at):
    """A new code: the old one stops working and the wrong tries start again from 0."""
    db = get_db()
    db.execute('UPDATE users SET code_hash = ?, code_sent_at = ?, code_tries = 0 WHERE id = ?',
               (code_hash, sent_at, user_id))
    db.commit()


def add_code_try(user_id):
    db = get_db()
    db.execute('UPDATE users SET code_tries = code_tries + 1 WHERE id = ?', (user_id,))
    db.commit()


def set_verified(user_id):
    """The code was right. It is cleared, so it cannot be used again."""
    db = get_db()
    db.execute("UPDATE users SET verified = 1, code_hash = '', code_sent_at = '' WHERE id = ?", (user_id,))
    db.commit()
