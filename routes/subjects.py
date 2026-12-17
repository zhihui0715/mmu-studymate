"""routes/subjects.py - add, edit and delete subjects.            [OWNER: Tan Yu Zhe]

Pages:  /subjects               the current trimester's subjects (?add=1 opens the add forms, ?edit=<id> one subject)
        /subjects/add           POST: save a new subject, typed by hand
        /subjects/add-mmu       POST: add one subject from the MMU list (subject_lists/mmu_subjects.json)
        /subjects/<id>/save     POST: save the edited subject
        /subjects/<id>/delete   POST: delete (its tasks go too)
W6: subjects belong to the current trimester (set on Profile), because every intake and trimester has
    different subjects. Pick a subject from the MMU list, or type your own if it is not there.
    Past trimesters' subjects are kept and listed at the bottom (read only).
"""
import re                                        # built-in: checks the colour code

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import database
from data import MMU_SUBJECTS
from helpers import current_term_id, form_text, login_required, parse_weight

bp = Blueprint('subjects', __name__)

KNOWN = {s['code']: s for s in MMU_SUBJECTS}     # the MMU list by code: {'CSP1123': {...}, ...}


def render_subjects(error='', editing=None, typed=None, adding=False):
    """Draws the page. `typed` keeps what the user typed after an error. `adding` opens the add forms."""
    user_id = g.user['id']
    t = g.user['trimester']                      # the current trimester, or None
    subjects = database.list_subjects(user_id, t['id']) if t else []
    have = {s['code'] for s in subjects}
    past = database.list_terms(user_id)[1:]      # newest first: [1:] = the trimesters before the current one
    for term in past:
        term['subjects'] = database.list_subjects(user_id, term['id'])
    return render_template(
        'subjects.html', subjects=subjects, past=past, error=error, editing=editing, typed=typed or {},
        missing=[(code, s['name']) for code, s in KNOWN.items() if code not in have],
        open_forms=adding or not subjects,       # add forms open when asked, or when there are no subjects yet
        ended=bool(t) and g.today > t['exam_end'])


def term_needed():
    """Subjects belong to a trimester, so adding one needs a saved trimester.
    Returns a redirect to Profile when there is none yet, otherwise None."""
    if current_term_id() is None:
        flash('Set up your trimester on the Profile page first.')
        return redirect(url_for('account.profile'))
    return None


def back_to_add():
    """Back to the Subjects page with the add forms open and in view."""
    return redirect(url_for('subjects.subjects', add=1, _anchor='add'))


def read_subject_form():
    """Reads the add/edit form. Returns (fields, error); error is '' when all is fine."""
    fields = {
        'code': form_text('code', 20).upper(), 'name': form_text('name', 80),
        'lecturer': form_text('lecturer', 80) or 'Lecturer',
        'weight': request.form.get('weight', ''), 'color': request.form.get('color', ''),
    }
    weight = parse_weight(fields['weight'])
    if not fields['code'] or not fields['name']:
        return fields, 'Enter a subject code and name.'
    if weight is None:
        return fields, 'Weight must be between 0.1 and 3.'
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', fields['color']):     # e.g. #9BE15D
        return fields, 'Choose a valid colour.'
    fields['weight'] = weight
    return fields, ''


@bp.route('/subjects')
@login_required
def subjects():
    edit_text = request.args.get('edit', '')
    editing = int(edit_text) if edit_text.isdigit() else None
    if editing and not database.get_subject(g.user['id'], editing):
        editing = None                           # not your subject: just show the list
    return render_subjects(editing=editing, adding=bool(request.args.get('add')))


@bp.post('/subjects/add')
@login_required
def subject_add():
    stop = term_needed()
    if stop:
        return stop
    fields, error = read_subject_form()
    if error:
        return render_subjects(error, typed=fields, adding=True)
    database.add_subject(g.user['id'], current_term_id(), fields['code'], fields['name'], fields['lecturer'],
                         fields['weight'], fields['color'])
    flash('Subject added')
    return back_to_add()


@bp.post('/subjects/add-mmu')
@login_required
def subject_add_mmu():
    """Adds one subject from the MMU list. Only codes in the list are accepted."""
    stop = term_needed()
    if stop:
        return stop
    code = request.form.get('code', '')
    s = KNOWN.get(code) or abort(400)
    if code in {x['code'] for x in database.list_subjects(g.user['id'], current_term_id())}:
        flash(f'You already have {code}.')
    else:
        database.add_subject(g.user['id'], current_term_id(), s['code'], s['name'], s['lecturer'], s['weight'], s['color'])
        flash(f'{code} added')
    return back_to_add()


@bp.post('/subjects/<int:subject_id>/save')
@login_required
def subject_save(subject_id):
    database.get_subject(g.user['id'], subject_id) or abort(404)   # 404 if not your subject
    fields, error = read_subject_form()
    if error:
        return render_subjects(error, editing=subject_id, typed=fields)
    database.update_subject(g.user['id'], subject_id, fields['code'], fields['name'], fields['lecturer'],
                            fields['weight'], fields['color'])
    flash('Subject saved')
    return redirect(url_for('subjects.subjects'))


@bp.post('/subjects/<int:subject_id>/delete')
@login_required
def subject_delete(subject_id):
    database.delete_subject(g.user['id'], subject_id)
    return redirect(url_for('subjects.subjects'))
