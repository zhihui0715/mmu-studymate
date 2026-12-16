"""routes/account.py - welcome page, sign up, log in, log out, profile.     [OWNER: Zhi Hui]

W2: welcome, sign up, log in, log out.
W3: /profile (edit name, email, course) and change password.
W4: trimester card on /profile: "Week N of 14" and a week strip.
After W4 feedback: the student types 4 dates (Week 1 start, teaching end, exam start, exam end).
    An MMU term from the list only fills the boxes in, the typed dates are what gets saved.
    The Semester dropdown was removed: it was only a label and nothing used it.
W5: Sound on/off button (top bar) and Delete account (Profile page).
W6: one trimester at a time. The student types the MMU term (e.g. 2710), picks Foundation 1, 2 or 3 and
    types 6 dates (teaching, study week, exams). When it has ended, the same card starts the next one and
    the old one is kept as history. No dropdown, no auto detect: for a term in terms/*.json
    (2610, 2620, 2630) typing its name only fills the dates in (static/js/trimester.js).
Passwords are never stored: generate_password_hash() makes a one-way hash (单向加密).
"""
import sqlite3                                   # built-in: to catch IntegrityError

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import database
import game                                      # W4: trimester rules
from data import TERM_DATES, TERMS               # W6: the 6 date names, MMU terms from terms/*.json
from helpers import form_text, is_valid_email, login_required, parse_date, redirect_back

bp = Blueprint('account', __name__)              # page names start with 'account.'

AFTER_LOGIN = 'dashboard.dashboard'              # W3 (Kong): login now goes to his dashboard


@bp.route('/')
def home():
    if g.user:
        return redirect(url_for(AFTER_LOGIN))
    return render_template('landing.html')


@bp.route('/login', methods=['GET', 'POST'])     # GET = show form, POST = form submitted
def login():
    if g.user:
        return redirect(url_for(AFTER_LOGIN))
    error, email = '', ''
    if request.method == 'POST':
        email = form_text('email', 254).lower()
        password = request.form.get('password', '')
        if not is_valid_email(email):
            error = 'Enter a valid email, for example name@gmail.com.'
        elif not password:
            error = 'Enter your password.'
        else:
            account = database.get_user_by_email(email)
            if account and check_password_hash(account['password_hash'], password):
                session.clear()
                session['uid'] = account['id']   # this browser is now logged in
                return redirect(url_for(AFTER_LOGIN))
            error = 'Wrong email or password.'    # same message: hides which emails exist
    return render_template('login.html', error=error, email=email)


@bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if g.user:
        return redirect(url_for(AFTER_LOGIN))
    error, name, email = '', '', ''
    if request.method == 'POST':
        name = form_text('name', 60)
        email = form_text('email', 254).lower()
        password = request.form.get('password', '')
        if not name:
            error = 'Please enter your name.'
        elif not is_valid_email(email):
            error = 'Enter a valid email, for example name@gmail.com.'
        elif not 8 <= len(password) <= 128:
            error = 'Use 8 to 128 characters for your password.'
        elif password != request.form.get('password2', ''):
            error = 'The two passwords do not match.'
        elif database.get_user_by_email(email):
            error = 'An account with this email already exists.'
        else:
            try:
                user_id = database.create_user(name, email, generate_password_hash(password))
            except sqlite3.IntegrityError:        # same email at the same moment (UNIQUE)
                error = 'An account with this email already exists.'
            else:
                session.clear()
                session['uid'] = user_id
                return redirect(url_for(AFTER_LOGIN))
    return render_template('signup.html', error=error, name=name, email=email)


@bp.post('/logout')                               # POST only: a link can't log you out
def logout():
    session.clear()
    return redirect(url_for('account.home'))


# ---------- W3: profile and password ----------

def render_profile(profile_error='', password_error='', values=None, tri_error='', tri_values=None,
                   delete_error=''):
    """`values` / `tri_values` = what the student typed, shown again after an error (default: what is saved)."""
    t = g.user['trimester']                       # W4: dict of 4 dates, or None
    return render_template('profile.html', profile_error=profile_error, password_error=password_error,
                           delete_error=delete_error,
                           values=values or g.user, terms=TRIMESTERS,
                           tri=game.trimester_status(t, g.today), today=g.today,
                           tri_error=tri_error, tri_values=tri_values or _saved_trimester_text(t))


def _saved_trimester_text(t):
    """The saved dates as '2026-11-09' text for the date boxes ('' each if nothing saved)."""
    return {f: t[f].isoformat() if t else '' for f in database.TRIMESTER_FIELDS}


@bp.route('/profile')
@login_required
def profile():
    return render_profile()


@bp.post('/profile')
@login_required
def profile_save():
    name, course = form_text('name', 60), form_text('course', 120)
    email = form_text('email', 254).lower()
    typed = {'name': name, 'email': email, 'course': course}
    other = database.get_user_by_email(email)    # someone else with this email?

    if not name:
        return render_profile(profile_error='Please enter your name.', values=typed)
    if not is_valid_email(email):
        return render_profile(profile_error='Enter a valid email address.', values=typed)
    if not course:
        return render_profile(profile_error='Please enter your course.', values=typed)
    if other and other['id'] != g.user['id']:
        return render_profile(profile_error='Another account already uses this email.', values=typed)

    try:
        database.update_profile(g.user['id'], name, email, course)
    except sqlite3.IntegrityError:                # same email saved by someone at the same moment
        return render_profile(profile_error='Another account already uses this email.', values=typed)
    flash('Profile saved')
    return redirect(url_for('account.profile'))   # redirect after POST: refresh will not resend the form


@bp.post('/profile/password')
@login_required
def password_save():
    new_password = request.form.get('new', '')
    # The current password must be right first, so a borrowed logged-in laptop cannot change it
    if not check_password_hash(g.user['password_hash'], request.form.get('current', '')):
        return render_profile(password_error='Current password is incorrect.')
    if not 8 <= len(new_password) <= 128:
        return render_profile(password_error='Use 8 to 128 characters for the new password.')
    if new_password != request.form.get('new2', ''):
        return render_profile(password_error='The two new passwords do not match.')

    database.set_password_hash(g.user['id'], generate_password_hash(new_password))
    flash('Password updated')
    return redirect(url_for('account.profile'))


# ---------- W4: trimester dates (changed after W4 feedback) ----------

@bp.post('/profile/trimester')
@login_required
def trimester_save():
    """Saves the 4 trimester dates. All 4 empty -> tracking turned off."""
    typed = {f: form_text(f, 10) for f in database.TRIMESTER_FIELDS}
    if not any(typed.values()):
        database.clear_trimester_dates(g.user['id'])
        flash('Trimester dates cleared')
        return redirect(url_for('account.profile'))

    dates = {f: parse_date(text) for f, text in typed.items()}
    if None in dates.values():                    # a box is empty or not a real date
        return render_profile(tri_error='Fill in all 4 dates (or leave all 4 empty to turn this off).',
                              tri_values=typed)
    error = game.check_trimester(dates)
    if error:
        return render_profile(tri_error=error, tri_values=typed)

    database.set_trimester_dates(g.user['id'], typed)
    flash('Trimester dates saved')
    return redirect(url_for('account.profile'))


# ---------- W5: sound button and delete account ----------

@bp.post('/settings/sound')
@login_required
def toggle_sound():
    """The Sound button in the top bar: on -> off, off -> on."""
    database.update_setting(g.user['id'], 'sound_on', 0 if g.user['sound_on'] else 1)
    return redirect_back()


@bp.post('/profile/delete')
@login_required
def delete_account():
    """Deletes the account and all its data, then logs out.
    The current password must be right first, so a borrowed logged-in laptop cannot delete it."""
    if not check_password_hash(g.user['password_hash'], request.form.get('password', '')):
        return render_profile(delete_error='Password is incorrect. Your account was not deleted.')
    database.delete_user(g.user['id'])            # ON DELETE CASCADE removes the rest
    session.clear()                               # log out (the old login points to nobody now)
    flash('Your account has been deleted')        # after clear(), so the message survives
    return redirect(url_for('account.home'))
