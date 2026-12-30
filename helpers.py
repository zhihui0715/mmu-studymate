"""helpers.py - small tools the route files share.

Kong or Tan needs a change here? Tell Zhi Hui.
"""
import math                                 # built-in: isfinite()
import re                                   # built-in: pattern matching
from datetime import date                   # built-in: dates
from functools import wraps                 # built-in: keeps a function's name when wrapping it

from flask import g, redirect, request, session, url_for

import rules                                # project file (W4)


# ---------- login and form input ----------

def login_required(view):
    """Put @login_required above a route to make it members-only (装饰器 decorator)."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:                  # nobody logged in
            return redirect(url_for('account.login'))
        return view(*args, **kwargs)
    return wrapped


def reward_effects(bursts, chime=True):                       # W5
    """Asks for fireworks (and the chime) on the NEXT page that loads. Python cannot play a sound,
    so we leave a note in the session; base.html reads it once and static/js/effects.js plays it."""
    session['fx'] = {'bursts': bursts, 'chime': chime}


def is_valid_email(email):
    """something@something.something, at most 254 characters."""
    return bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email)) and len(email) <= 254


def is_mmu_email(email):
    """True for an address at mmu.edu.my or a part of it, e.g. name@student.mmu.edu.my."""
    # Only plain letters, digits and . _ + - before one @, so nothing can be hidden in the address
    return bool(re.fullmatch(r'[a-z0-9._+-]+@([a-z0-9-]+\.)*mmu\.edu\.my', email))


def parse_date(text):
    """'2026-10-05' -> date(2026, 10, 5). None if it is not a real date."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text or ''):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:                      # e.g. 2026-02-31
        return None


def form_text(name, limit=500):
    """One text box from the form: spaces trimmed, cut to `limit` characters."""
    return (request.form.get(name) or '').strip()[:limit]


def redirect_back(default='dashboard.dashboard'):     # W3
    """Sends the user back to the page the form was on (the hidden 'next' field, from W4).
    Only addresses inside our own site are accepted (one leading '/'), so a fake form
    cannot send the user to another website (open redirect)."""
    target = request.form.get('next', '')
    if target.startswith('/') and not target.startswith('//') and '\\' not in target:
        return redirect(target)
    return redirect(url_for(default))


def week_of(day_text):                      # W4
    """'Wk 6' for a date in the teaching weeks, 'Study week' / 'Break' / 'Exams' after teaching,
    '' if no trimester is saved or the date is outside it. Tan shows it on every task card."""
    t = g.user['trimester'] if g.get('user') else None
    day = parse_date(day_text)
    if t is None or day is None:
        return ''
    phase = rules.trimester_phase(t, day)
    if phase == 'teaching':
        return f"Wk {rules.week_number(t['teach_start'], day)}"
    return {'study': 'Study week', 'break': 'Break', 'exam': 'Exams'}.get(phase, '')


def current_term_id():                      # W6
    """The id of the student's current trimester (user_terms), or None if none is saved yet.
    Subjects and tasks are read for this trimester only."""
    t = g.user['trimester'] if g.get('user') else None
    return t['id'] if t else None


# ---------- subject input ----------

def parse_weight(text):
    """Subject weight: above 0 and at most 3. None if not."""
    try:
        weight = float(text)
    except (TypeError, ValueError):
        return None
    return weight if 0 < weight <= 3 and math.isfinite(weight) else None   # blocks 'nan' and 'inf'


# ---------- task input (W3) ----------

MAX_EST_HOURS = 40                          # the longest study estimate one task may have


def parse_hours(text, low=0.0, high=MAX_EST_HOURS):
    """'2.5' -> 2.5. Empty means 0. None if it is not a number from low to high."""
    text = (text or '').strip()
    if not text:
        return 0.0
    try:
        value = float(text)
    except ValueError:
        return None
    return round(value, 2) if math.isfinite(value) and low <= value <= high else None


def describe_all(tasks):                    # W4
    """Adds the card fields (label, overdue, done, pw) to every task. See rules.describe_task."""
    return [rules.describe_task(t, g.today) for t in tasks]
