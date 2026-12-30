"""seed_demo.py - fills the demo accounts for the supervisor check.      [OWNER: Zhi Hui]

Run:     python seed_demo.py        (run it again to reset the demo accounts)
Log in:  demo@studymate.test, steady@, relaxed@ or new@studymate.test, password demo12345

W7: one JSON file per account in demo_accounts/, so the data can be changed without touching this code.
Days in those files count from today (-3 = three days ago, 2 = in two days), so run this on the morning
of the demo. W8: a task with "subject": null has no subject. Only these accounts are touched, real accounts are safe. The data is made up.
"""
from datetime import date, timedelta             # built-in: day maths

from werkzeug.security import generate_password_hash   # third-party (comes with Flask)

import database                                  # project files
from app import app
from data import COLUMN_NAMES, MMU_SUBJECTS, TERMS, load_json_folder

PASSWORD = 'demo12345'
ACCOUNTS = load_json_folder('demo_accounts')     # {'1_busy': {...}, '2_steady': {...}, ...}
SUBJECTS = {s['code']: s for s in MMU_SUBJECTS}


def add_trimester(user_id, trimester):
    """Saves one trimester with its subjects. Returns (trimester id, {subject code: subject id})."""
    term_id = database.add_term(user_id, trimester['term'], trimester['foundation'], TERMS[trimester['term']])
    for code in trimester['subjects']:
        s = SUBJECTS[code]
        database.add_subject(user_id, term_id, code, s['name'], s['lecturer'], s['weight'], s['color'])
    return term_id, {s['code']: s['id'] for s in database.list_subjects(user_id, term_id)}


def add_task(user_id, term_id, subject_ids, task, today):
    """Saves one task, open or completed. Returns its activity log lines as [(time, action), ...]."""
    def stamp(days, clock):
        return f'{today + timedelta(days=days)} {clock}'

    task_id = database.add_task(user_id, term_id, {
        'subject_id': subject_ids[task['subject']] if task['subject'] else None, 'name': task['name'], 'description': task['description'],
        'type': task['type'], 'due': (today + timedelta(days=task['due'])).isoformat(),
        'priority': task['priority'], 'est_hours': task['hours']})
    lines = [(stamp(task['added'], '09:00'), f"Added: {task['name']}")]
    if 'finished' in task:
        database.set_task_status(user_id, task_id, 'done', (today + timedelta(days=task['finished'])).isoformat())
        lines.append((stamp(task['finished'], '17:30'), f"Completed: {task['name']}"))
    elif task['status'] != 'todo':
        database.set_task_status(user_id, task_id, task['status'])
        lines.append((stamp(-1, '16:00'), f"Moved to {COLUMN_NAMES[task['status']]}: {task['name']}"))

    # The app always saves "now" as the created and updated time, so put the demo times back
    db = database.get_db()
    db.execute('UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?', (lines[0][0], lines[-1][0], task_id))
    db.commit()
    return lines


def seed_account(account, today):
    """Deletes the old copy of one demo account and builds it again."""
    old = database.get_user_by_email(account['email'])
    if old:
        database.delete_user(old['id'])          # its trimesters, tasks, journal and log go too
    user_id = database.create_user(account['name'], account['email'], generate_password_hash(PASSWORD))

    add_trimester(user_id, account['past_trimester'])            # first = history
    term_id, subject_ids = add_trimester(user_id, account['trimester'])   # newest = the current one

    log = []
    for task in account['done_tasks'] + account['open_tasks']:
        log += add_task(user_id, term_id, subject_ids, task, today)

    for entry in account['journal']:
        day = (today - timedelta(days=entry['days_ago'])).isoformat()
        database.save_journal_entry(user_id, day, entry['mood'], entry['went_well'], entry['improve'], entry['hours'])
        log.append((f'{day} 08:30', 'Logged in'))

    db = database.get_db()
    db.executemany('INSERT INTO activity_log (user_id, created_at, action) VALUES (?, ?, ?)',
                   [(user_id, time, action) for time, action in sorted(log)])     # oldest first
    db.commit()


def seed_group():
    """W8: one group led by the steady account, with an invitation waiting for the busy account."""
    leader = database.get_user_by_email('steady@studymate.test')
    invited = database.get_user_by_email('demo@studymate.test')
    database.add_invite(database.create_group(leader['id'], 'Mini IT Project demo'), invited['id'])


def seed(today):
    for account in ACCOUNTS.values():
        seed_account(account, today)
    seed_group()


if __name__ == '__main__':
    with app.app_context():
        seed(date.today())
    print(f'Demo accounts ready. Password for all: {PASSWORD}')
    for account in ACCOUNTS.values():
        print(f"  {account['email']:<24} {account['about']}")
