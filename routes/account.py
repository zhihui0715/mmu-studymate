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
W7: every login is saved in the activity log; Profile shows the latest ones.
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
                database.log_activity(account['id'], 'Logged in')   # W7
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
                database.log_activity(user_id, 'Signed up')          # W7: signing up also logs in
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
    t = g.user['trimester']                       # W6: the current trimester, or None
    starting = _starting_new(t)
    if tri_values is None:                        # empty form to start one, the saved values to change it
        tri_values = ({'has_study': True} if starting else      # W6: a new form starts with the study week ticked
                      {**t, **{f: t[f].isoformat() if t[f] else '' for f in TERM_DATES},
                       'has_study': t['study_start'] is not None})
    past = database.list_terms(g.user['id'])[1:]  # newest first, so [1:] = every trimester before the current one
    return render_template('profile.html', profile_error=profile_error, password_error=password_error,
                           delete_error=delete_error,
                           values=values or g.user, known_terms=TERMS, past=past, starting=starting,
                           tri=game.trimester_status(t, g.today), today=g.today,
                           tri_error=tri_error, tri_values=tri_values,
                           activity=[{**a, 'time': game.time_label(a['created_at'])}     # W7: latest logins
                                     for a in database.list_activity(g.user['id'], 5)])


def _starting_new(t):
    """True when saving the form starts a new trimester: there is none yet, or the current one has ended.
    Otherwise saving changes the current one."""
    return t is None or g.today > t['exam_end']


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


# ---------- W4: trimester dates (W6: one trimester at a time) ----------

@bp.post('/profile/trimester')
@login_required
def trimester_save():
    """Starts a new trimester (none yet, or the current one has ended), or changes the current one."""
    user_id = g.user['id']
    t = g.user['trimester']
    starting = _starting_new(t)

    typed = {f: form_text(f, 10) for f in TERM_DATES}
    typed['name'] = form_text('term_name', 30)
    typed['foundation'] = request.form.get('foundation', '')
    typed['has_study'] = request.form.get('has_study') == '1'   # W6: the study week is optional
    if not typed['has_study']:
        typed['study_start'] = typed['study_end'] = ''        # no study week: saved empty
    dates = {f: parse_date(typed[f]) for f in TERM_DATES}
    needed = [f for f in TERM_DATES if typed['has_study'] or not f.startswith('study')]
    others = {x['name'].lower() for x in database.list_terms(user_id) if starting or x['id'] != t['id']}
    if not typed['name']:
        error = 'Enter your MMU term, e.g. 2710.'
    elif typed['name'].lower() in others:
        error = f"You already had trimester {typed['name']}."
    elif typed['foundation'] not in ('1', '2', '3'):
        error = 'Choose Trimester 1, 2 or 3.'
    elif any(dates[f] is None for f in needed):       # a box is empty or not a real date
        error = 'Fill in all 6 dates.' if typed['has_study'] else 'Fill in the teaching and exam dates.'
    else:
        error = game.check_trimester(dates)
    if error:
        return render_profile(tri_error=error, tri_values=typed)

    if starting:
        database.add_term(user_id, typed['name'], int(typed['foundation']), typed)
        flash(f"Trimester {typed['name']} saved. Now add your subjects for it.")
        return redirect(url_for('subjects.subjects'))
    database.update_term(user_id, t['id'], typed['name'], int(typed['foundation']), typed)
    flash('Trimester saved')
    return redirect(url_for('account.profile'))


@bp.post('/profile/trimester/delete')
@login_required
def trimester_delete():
    """Deletes the current trimester with its subjects and tasks (ON DELETE CASCADE).
    The trimester before it (if any) becomes current again."""
    t = g.user['trimester']
    if t:
        database.delete_term(g.user['id'], t['id'])
        flash(f"Trimester {t['name']} deleted")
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
