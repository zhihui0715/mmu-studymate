"""database/activity.py - activity log, and the dates the Achievements page reads.   [OWNER: Zhi Hui]"""
from database.connection import _all, _now, get_db

TABLES = """
CREATE TABLE IF NOT EXISTS activity_log (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action      TEXT NOT NULL,                            -- e.g. Logged in, Completed: Lab report
    created_at  TEXT NOT NULL                             -- e.g. 2026-12-29 14:32
);
"""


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
