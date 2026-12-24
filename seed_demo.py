"""seed_demo.py - fills one demo account for the supervisor check.      [OWNER: Zhi Hui]

Run:     python seed_demo.py        (run it again to reset the demo account)
Log in:  demo@studymate.test / demo12345
W7: only this account is touched, real accounts are safe. Every date counts from today, so run it on the
morning of the demo. The data is made up, for showing the features.
"""
from datetime import date, timedelta             # built-in: day maths

from werkzeug.security import generate_password_hash   # third-party (comes with Flask)

import database                                  # project files
from app import app
from data import MMU_SUBJECTS, TERMS

NAME, EMAIL, PASSWORD = 'Demo Student', 'demo@studymate.test', 'demo12345'
TERM = '2630'
SUBJECT_CODES = ('CMT1134', 'CPP1113', 'LAE1113', 'CSP1123')    # CSP1123 has weight 1.5, the others 1.0

# Open tasks: name, subject, type, priority, due in how many days, study hours, column
# The 5 upcoming ones give a different first task or order for each sort button.
OPEN_TASKS = [
    ('Physics worksheet 7', 'CPP1113', 'Assignment', 'Low', -1, 1, 'todo'),             # overdue
    ('English reflection', 'LAE1113', 'Assignment', 'Medium', 0, 1, 'prog'),            # due today
    ('English reading quiz', 'LAE1113', 'Quiz', 'Low', 1, 1, 'todo'),                   # Due date sort: first
    ('Maths III tutorial', 'CMT1134', 'Assignment', 'High', 2, 3, 'todo'),              # Smart sort: first
    ('Physics lab report', 'CPP1113', 'Assignment', 'Critical', 6, 5, 'todo'),          # Priority sort: first
    ('Mini IT progress update', 'CSP1123', 'Assignment', 'Medium', 3, 2, 'prog'),       # same as the next one,
    ('Physics tutorial', 'CPP1113', 'Assignment', 'Medium', 3, 2, 'todo'),              # but a heavier subject
]

# Completed tasks, 4 per week for the past 4 weeks (they give the workload card "your usual").
# weeks ago: 4 x (name, subject, priority). Due and finished days: see WEEK_DAYS.
DONE_TASKS = {
    4: [('Maths III exercise 1', 'CMT1134', 'High'), ('Physics worksheet 3', 'CPP1113', 'Medium'),
        ('English essay plan', 'LAE1113', 'Medium'), ('Mini IT market research', 'CSP1123', 'Low')],
    3: [('Physics quiz 1', 'CPP1113', 'Critical'), ('Maths III exercise 2', 'CMT1134', 'High'),
        ('English essay draft', 'LAE1113', 'Medium'), ('Physics worksheet 4', 'CPP1113', 'Medium')],
    2: [('Maths III exercise 3', 'CMT1134', 'Medium'), ('Physics lab prep', 'CPP1113', 'High'),
        ('English essay final', 'LAE1113', 'High'), ('Mini IT page layout', 'CSP1123', 'Low')],
    1: [('Maths III quiz 2', 'CMT1134', 'Critical'), ('Physics worksheet 6', 'CPP1113', 'Medium'),
        ('English vocabulary list', 'LAE1113', 'High'), ('Maths III exercise 4', 'CMT1134', 'High')],
}
WEEK_DAYS = [(1, 0), (2, 1), (4, 1), (5, 4)]     # (due, finished) in days after that week starts; the 3rd is early

# Journal of the past 28 days, oldest first: (mood 1 to 5, study hours). None = no entry that day.
JOURNAL = [(3, 1.5), (3, 2), (2, 1), None, (3, 2), (4, 2.5), (3, 1),
           (2, 3), (2, 3.5), (3, 3), (2, 2.5), None, (3, 2), (3, 2.5),
           (4, 2), (4, 1.5), None, (4, 2), (3, 1), (4, 2), (4, 1.5),
           (3, 2.5), (4, 3), (4, 2), (5, 2.5), (4, 2), (3, 1.5), (4, 2)]


def add(user_id, subject_id, name, kind, priority, due, hours, created):
    """Adds one task. add_task always saves "now" as the created time, so it is moved to `created`."""
    task_id = database.add_task(user_id, {'subject_id': subject_id, 'name': name, 'description': '', 'type': kind,
                                          'due': due.isoformat(), 'priority': priority, 'est_hours': hours})
    stamp = f'{created.isoformat()} 09:00'
    database.get_db().execute('UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?', (stamp, stamp, task_id))
    database.get_db().commit()
    return task_id


def seed(today):
    old = database.get_user_by_email(EMAIL)
    if old:
        database.delete_user(old['id'])          # start clean: its tasks and journal go too
    user_id = database.create_user(NAME, EMAIL, generate_password_hash(PASSWORD))
    term_id = database.add_term(user_id, TERM, 3, TERMS[TERM])
    for s in MMU_SUBJECTS:
        if s['code'] in SUBJECT_CODES:
            database.add_subject(user_id, term_id, s['code'], s['name'], s['lecturer'], s['weight'], s['color'])
    ids = {s['code']: s['id'] for s in database.list_subjects(user_id, term_id)}

    for weeks_ago, rows in DONE_TASKS.items():
        start = today - timedelta(weeks=weeks_ago)
        for (name, code, priority), (due, finished) in zip(rows, WEEK_DAYS):
            task_id = add(user_id, ids[code], name, 'Assignment', priority, start + timedelta(days=due), 2,
                          start - timedelta(days=5))
            database.set_task_status(user_id, task_id, 'done', (start + timedelta(days=finished)).isoformat())

    for name, code, kind, priority, due, hours, column in OPEN_TASKS:
        task_id = add(user_id, ids[code], name, kind, priority, today + timedelta(days=due), hours,
                      today - timedelta(days=4))
        if column != 'todo':
            database.set_task_status(user_id, task_id, column)

    for number, entry in enumerate(JOURNAL):
        if entry:
            day = today - timedelta(days=len(JOURNAL) - number)     # the last one is yesterday
            database.save_journal_entry(user_id, day.isoformat(), entry[0], 'Finished what I planned.',
                                        'Start earlier.', entry[1])


if __name__ == '__main__':
    with app.app_context():
        seed(date.today())
    print(f'Demo account ready. Log in with {EMAIL} / {PASSWORD}')
