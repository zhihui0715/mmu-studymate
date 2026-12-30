"""rules/email_code.py - when an email code still works.   [OWNER: Zhi Hui]

No Flask and no database here, just Python.
"""
from datetime import datetime, timedelta      # built-in: date + time, minutes

CODE_MINUTES = 10            # a code works for this long
MAX_CODE_TRIES = 5           # wrong codes before the student must ask for a new one
RESEND_SECONDS = 60          # wait between two codes


def code_problem(sent_at, tries, now):
    """'' if the student may still try this code, otherwise the message to show.
    sent_at = '2026-12-29T14:32:05' ('' = no code was sent)."""
    if not sent_at or now - datetime.fromisoformat(sent_at) > timedelta(minutes=CODE_MINUTES):
        return 'This code has expired. Send a new code.'
    if tries >= MAX_CODE_TRIES:
        return 'Too many wrong codes. Send a new code.'
    return ''


def resend_wait(sent_at, now):
    """Seconds the student still has to wait before asking for another code (0 = may ask now)."""
    if not sent_at:
        return 0
    return max(0, RESEND_SECONDS - int((now - datetime.fromisoformat(sent_at)).total_seconds()))
