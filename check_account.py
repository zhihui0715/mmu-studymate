"""check_account.py - automatic checks of the email code and the activity log.   [OWNER: Zhi Hui]

Run before every pull request:  python check_account.py
It uses its own temporary database, and a fake send_code, so no real email is sent.
"""
import os
import tempfile
from datetime import datetime, timedelta

os.environ['MAIL_ADDRESS'], os.environ['MAIL_APP_PASSWORD'] = 'team@test', 'not-real'

import database
import rules
import routes.verify
from app import app

app.config['DATABASE'] = os.path.join(tempfile.mkdtemp(), 'check.db')
sent = []                                        # the codes "emailed" so far
routes.verify.send_code = lambda to, code, minutes: sent.append(code) or True
with app.app_context():
    database.init_db()

EMAIL = 'ali@student.mmu.edu.my'
FORM = {'name': 'Ali', 'email': EMAIL, 'password': 'password1', 'password2': 'password1'}


def text(reply):
    return reply.data.decode()


def account():
    with app.app_context():
        return database.get_user_by_email(EMAIL)


def set_sent(minutes_ago):
    """Pretends the last code was sent some minutes ago."""
    stamp = (datetime.now() - timedelta(minutes=minutes_ago)).isoformat(timespec='seconds')
    with app.app_context():
        database.get_db().execute('UPDATE users SET code_sent_at = ?', (stamp,))
        database.get_db().commit()


# Only MMU emails can sign up
ali = app.test_client()
for wrong in ('ali@gmail.com', 'ali@fakemmu.edu.my', 'ali@mmu.edu.my.evil.com', 'ali@gmail.com,.mmu.edu.my',
              'ali@gmail.com(.mmu.edu.my'):
    assert 'Use your MMU student email' in text(ali.post('/signup', data={**FORM, 'email': wrong})), wrong

# Sign up sends a code. Before it is typed, no other page opens and only its hash is saved.
assert ali.post('/signup', data=FORM).location == '/verify'
assert len(sent) == 1 and len(sent[0]) == 6 and sent[0] not in account()['code_hash']
assert ali.get('/dashboard').location == '/login'
assert 'just sent' in text(app.test_client().post('/signup', data=FORM))        # no email flood

# Wrong code, too many tries, then a new code (after 60 seconds)
bad = '000000' if sent[0] != '000000' else '111111'
for _ in range(rules.MAX_CODE_TRIES):
    assert 'Wrong code' in text(ali.post('/verify', data={'code': bad}))
assert 'Too many' in text(ali.post('/verify', data={'code': sent[0]}))          # even the right one is refused now
ali.post('/verify/resend')
assert len(sent) == 1                                                           # too soon
set_sent(2)
ali.post('/verify/resend')
assert len(sent) == 2

# An expired code is refused
set_sent(11)
assert 'expired' in text(ali.post('/verify', data={'code': sent[1]}))

# Leaving and logging in again comes back to the code page with a new code
back = app.test_client()
assert back.post('/login', data={'email': EMAIL, 'password': 'password1'}).location == '/verify' and len(sent) == 3
assert back.post('/verify', data={'code': sent[2]}).location == '/dashboard'
assert back.get('/dashboard').status_code == 200 and account()['verified'] == 1
back.post('/logout')
assert back.post('/login', data={'email': EMAIL, 'password': 'password1'}).location == '/dashboard'   # only once
back.post('/profile', data={'name': 'Ali B', 'email': 'x@mmu.edu.my', 'course': 'FCI'})     # a sent email is ignored
assert account()['name'] == 'Ali B' and 'name="email"' not in text(back.get('/profile'))

# Wrong email? Go back: the unfinished account is deleted
lee = app.test_client()
lee.post('/signup', data={**FORM, 'email': 'lee@student.mmu.edu.my'})
lee.post('/verify/cancel')
with app.app_context():
    assert database.get_user_by_email('lee@student.mmu.edu.my') is None

# ---------- activity log ----------
back.post('/profile/trimester', data={
    'term_name': '2630', 'foundation': '3', 'teach_start': '2026-11-09', 'teach_end': '2027-02-14',
    'exam_start': '2027-02-18', 'exam_end': '2027-03-07'})
back.post('/subjects/add-mmu', data={'code': 'CSP1123'})
task = {'name': 'Report', 'type': 'Project', 'priority': 'High', 'due': '2027-01-20', 'subject_id': '1', 'est_hours': '4'}
back.post('/tasks/save', data=task)
back.post('/tasks/1/move', data={'status': 'prog'})
back.post('/tasks/1/move', data={'status': 'prog'})                             # same column: nothing to log
back.post('/tasks/1/complete')
back.post('/tasks/1/delete')
with app.app_context():
    actions = [a['action'] for a in database.list_activity(account()['id'])][::-1]
assert actions == ['Signed up', 'Logged out', 'Logged in', 'Added: Report', 'Moved to In progress: Report',
                   'Completed: Report', 'Deleted: Report'], actions
assert 'Completed' in text(back.get('/activity'))
assert ali.get('/activity').location == '/login'

# ---------- settings: theme colour and small menu ----------
assert back.post('/settings/theme', data={'theme': 'black'}).status_code == 400          # only the 3 MMU colours
back.post('/settings/theme', data={'theme': 'red'})
assert '--accent: #ed1b24' in text(back.get('/profile')) and '--accent: #00ff9c' in text(ali.get('/'))
assert back.post('/settings/menu', data={'next': '/tasks'}).location == '/tasks'
assert 'class="shell small"' in text(back.get('/tasks'))
back.post('/settings/menu')
assert 'class="shell small"' not in text(back.get('/tasks'))

# ---------- without the team Gmail in .env, sign up works without a code ----------
os.environ['MAIL_ADDRESS'] = ''
sam = app.test_client()
assert sam.post('/signup', data={**FORM, 'email': 'sam@test.my'}).location == '/dashboard' and len(sent) == 4

# ---------- an old login never opens a new student's account, and odd ids do not crash ----------
assert sam.post('/profile/delete', data={'password': 'password1'}).status_code == 302
old = app.test_client()
with old.session_transaction() as cookie:
    cookie['uid'] = 3                            # Sam's id, still in another browser
app.test_client().post('/signup', data={**FORM, 'email': 'new@test.my'})
assert old.get('/dashboard').location == '/login'
for address in ('/tasks?edit=²', '/subjects?edit=²'):
    assert back.get(address).status_code == 200, address
assert back.get('/groups/99999999999999999999').status_code == 404


print('check_account.py: all checks passed')
