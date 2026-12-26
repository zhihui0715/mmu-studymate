"""routes/tasks.py - add, edit and delete tasks.                [OWNER: Tan Yu Zhe]

Pages:  /tasks                  the task list (earliest due date first)
        /tasks?new=1            the list with an empty "add task" form
        /tasks?edit=<id>        the list with one task open for editing
        /tasks/save             POST: save a new or edited task
        /tasks/<id>/delete      POST: delete a task
        /tasks/<id>/complete    POST: tick a task done (W4, used by the dashboard task rows)
        /tasks/<id>/move        POST: move a card to another column (W4, arrows or drag and drop)
W3: a plain list. W4: kanban board (To do / In progress / Completed) + deadline labels.
After W4 feedback: cards show created / updated time (set in database.py).
W5: search and filters (filter_tasks), week tag on cards.
W6: only the current trimester's subjects and tasks (helpers.current_term_id); XP removed, finishing a
    task still plays the fireworks and chime; "Due" with a capital D on the cards.
W7: "day" filter (tasks due on one day), used by the Calendar link. Adding, moving, completing and
    deleting a task is saved in the activity log (Zhi Hui).
"""
from datetime import timedelta                   # built-in: "3 days from today"

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import database
from data import COLUMN_NAMES, COLUMNS, PRIORITIES, TASK_TYPES
from helpers import (MAX_EST_HOURS, current_term_id, describe_all, form_text, login_required, parse_date,
                     parse_hours, redirect_back, reward_effects)

bp = Blueprint('tasks', __name__)                # page names start with 'tasks.'

FILTER_KEYS = ('q', 'subject', 'priority', 'type', 'status', 'day')    # W5: the boxes of the filter bar (W7: day)


def filter_tasks(tasks, f):
    """W5: keeps only the tasks that match every filter. `f` = the filter bar values;
    an empty value means "do not filter on this". The order stays the same (earliest due first)."""
    q = f['q'].lower()
    return [
        t for t in tasks
        if (not q or q in (t['name'] + ' ' + t['description']).lower())     # keyword in name or description
        and (not f['subject'] or str(t['subject_id']) == f['subject'])
        and (not f['priority'] or t['priority'] == f['priority'])
        and (not f['type'] or t['type'] == f['type'])
        and (not f['status'] or t['status'] == f['status'])
        and (not f['day'] or t['due'] == f['day'])                          # W7: due on this day
    ]


def render_tasks(editing=None, form_task=None, error=''):
    """Draws the page. `editing` is None, 'new', or the id of the task being edited."""
    user_id = g.user['id']
    subjects = database.list_subjects(user_id, current_term_id())     # W6: this trimester only
    if editing and form_task is None:
        if editing == 'new':
            # sensible defaults: first subject, Medium priority, due in 3 days
            form_task = {'name': '', 'description': '', 'type': 'Assignment', 'priority': 'Medium',
                         'subject_id': subjects[0]['id'] if subjects else 0,
                         'due': (g.today + timedelta(days=3)).isoformat(), 'est_hours': 0}
        else:
            form_task = database.get_task(user_id, editing)

    # W5: the filter bar values come from the address, e.g. /tasks?priority=High
    f = {key: request.args.get(key, '').strip() for key in FILTER_KEYS}
    # W4: add labels (describe_all), then split the tasks into the 3 columns by status
    tasks = filter_tasks(describe_all(database.list_tasks(user_id, current_term_id())), f)
    board = {column: [t for t in tasks if t['status'] == column] for column in COLUMNS}
    return render_template(
        'tasks.html', board=board, columns=COLUMNS, column_names=COLUMN_NAMES, subjects=subjects,
        task_types=TASK_TYPES, priorities=PRIORITIES, editing=editing, form_task=form_task, error=error,
        max_hours=MAX_EST_HOURS, filters=f,
    )


@bp.route('/tasks')
@login_required
def tasks():
    editing = None
    if request.args.get('new'):
        editing = 'new'
    elif request.args.get('edit', '').isdigit():
        editing = int(request.args['edit'])
        if not database.get_task(g.user['id'], editing):
            editing = None                       # not your task (or deleted): just show the list
    return render_tasks(editing)


@bp.post('/tasks/save')
@login_required
def task_save():
    """Adds a new task, or saves changes when the form carries a task id."""
    user_id = g.user['id']
    task_id = request.form.get('id', '')
    editing = int(task_id) if task_id.isdigit() else 'new'
    if editing != 'new' and not database.get_task(user_id, editing):
        abort(404)                               # someone else's task id

    subject_text = request.form.get('subject_id', '')
    fields = {
        'name': form_text('name', 120), 'description': form_text('description', 500),
        'type': request.form.get('type', ''), 'priority': request.form.get('priority', ''),
        'due': form_text('due', 10),
        'subject_id': int(subject_text) if subject_text.isdigit() else 0,
    }
    est_text = form_text('est_hours', 10)
    est_hours = parse_hours(est_text)
    fields['est_hours'] = est_text if est_hours is None else est_hours   # typed text is shown again on an error

    # One check per field. The lists TASK_TYPES and PRIORITIES make sure only allowed values are saved.
    subject_ids = {s['id'] for s in database.list_subjects(user_id, current_term_id())}
    error = ''
    if not fields['name']:
        error = 'Give the task a name.'
    elif parse_date(fields['due']) is None:
        error = 'Choose a valid due date.'
    elif not subject_ids:
        error = 'Add a subject for this trimester first.'
    elif fields['subject_id'] not in subject_ids:          # W6: must be one of this trimester's subjects
        error = 'Choose one of your subjects.'
    elif fields['type'] not in TASK_TYPES:
        error = 'Choose a task type from the list.'
    elif fields['priority'] not in PRIORITIES:
        error = 'Choose a priority from the list.'
    elif est_hours is None:
        error = f'Estimated study time must be a number from 0 to {MAX_EST_HOURS} hours.'
    if error:
        return render_tasks(editing, form_task=fields, error=error)

    if editing == 'new':
        database.add_task(user_id, fields)
        database.log_activity(user_id, f"Added: {fields['name']}")                        # W7
        flash('Task added')
    else:
        database.update_task(user_id, editing, fields)
        flash('Task saved')
    return redirect(url_for('tasks.tasks'))


# ---------- W4: finishing and moving tasks ----------

def finish_task(task):
    """Marks a task done with today's date. W6: no XP any more; a small celebration stays."""
    database.set_task_status(g.user['id'], task['id'], 'done', g.today.isoformat())
    database.log_activity(g.user['id'], f"Completed: {task['name']}")                     # W7
    reward_effects(2)                            # fireworks + chime on the next page (Zhi Hui, W5)
    flash('Task completed')


@bp.post('/tasks/<int:task_id>/complete')
@login_required
def task_complete(task_id):
    """The round tick button (dashboard task rows)."""
    task = database.get_task(g.user['id'], task_id) or abort(404)   # not yours -> 404
    if task['status'] != 'done':                 # ticking twice does nothing
        finish_task(task)
    return redirect_back()


@bp.post('/tasks/<int:task_id>/move')
@login_required
def task_move(task_id):
    """Moves a card: ◀ ▶ buttons, or drag and drop (static/js/dragdrop.js posts the same form)."""
    task = database.get_task(g.user['id'], task_id) or abort(404)
    status = request.form.get('status', '')
    if status not in COLUMNS:                    # only todo / prog / done are allowed
        abort(400)
    if status != task['status']:
        if status == 'done':
            finish_task(task)                    # Completed goes through the same path as ticking
        else:
            database.set_task_status(g.user['id'], task_id, status)   # finished_on goes back to ''
            database.log_activity(g.user['id'], f"Moved to {COLUMN_NAMES[status]}: {task['name']}")   # W7
    return redirect_back('tasks.tasks')


@bp.post('/tasks/<int:task_id>/delete')
@login_required
def task_delete(task_id):
    task = database.get_task(g.user['id'], task_id)          # W7: its name, for the activity log
    database.delete_task(g.user['id'], task_id)  # AND user_id = ? inside: only your own
    if task:
        database.log_activity(g.user['id'], f"Deleted: {task['name']}")                   # W7
    flash('Task deleted')
    return redirect_back('tasks.tasks')          # back to the list (W4 forms send a 'next' address)
