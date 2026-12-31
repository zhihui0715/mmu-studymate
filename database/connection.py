"""database/connection.py - opens SQLite and runs queries.   [OWNER: Zhi Hui]"""
import sqlite3                              # built-in: talks to SQLite
from datetime import datetime               # built-in: the time now

from flask import current_app, g            # current_app = running app, g = storage for one request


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


def _one(sql, params=()):
    """First row as a dict, or None."""
    row = get_db().execute(sql, params).fetchone()
    return dict(row) if row else None


def _all(sql, params=()):
    """Every row as a list of dicts."""
    return [dict(row) for row in get_db().execute(sql, params).fetchall()]


def _now():
    """Local date and time as text, e.g. '2026-12-08 14:20' (after W4 feedback)."""
    return datetime.now().strftime('%Y-%m-%d %H:%M')
