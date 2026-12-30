"""check_groups.py - automatic checks of Group projects.           [OWNER: Zhi Hui]

Run before every pull request:  python check_groups.py
It uses its own temporary database, so your accounts are never touched.
"""
import os
import tempfile

os.environ['MAIL_ADDRESS'] = os.environ['MAIL_APP_PASSWORD'] = ''    # never send a real email from a check

import database
from app import app

app.config['DATABASE'] = os.path.join(tempfile.mkdtemp(), 'check.db')
with app.app_context():
    database.init_db()


def student(name):
    """Signs up a student and returns their own browser."""
    browser = app.test_client()
    browser.post('/signup', data={'name': name, 'email': f'{name}@test.my', 'password': 'password1', 'password2': 'password1'})
    return browser


def text(reply):
    return reply.data.decode()


def query(function, *args):
    with app.app_context():
        return function(*args)


ana, ben, cat = student('ana'), student('ben'), student('cat')      # user ids 1, 2, 3

# Ana makes a group and is its leader. Nobody else can open it.
ana.post('/groups/new', data={'name': 'G08'})
assert 'You are the leader' in text(ana.get('/groups/1'))
assert ben.get('/groups/1').status_code == 404 and app.test_client().get('/groups/1').status_code == 302

# Invitations: only a real account, only once, and the group opens after Accept
assert 'No StudyMate account' in text(ana.post('/groups/1/invite', data={'email': 'nobody@test.my'}))
ana.post('/groups/1/invite', data={'email': 'BEN@test.my'})
assert 'already in the group or invited' in text(ana.post('/groups/1/invite', data={'email': 'ben@test.my'}))
assert 'ana invited you to G08' in text(ben.get('/groups')) and ben.get('/groups/1').status_code == 404
assert cat.post('/groups/1/answer', data={'answer': 'accept'}).status_code == 404      # Cat was not invited
ben.post('/groups/1/answer', data={'answer': 'accept'})
assert ben.get('/groups/1').status_code == 200
assert 'ana@test.my' not in text(ben.get('/groups/1')) and 'ben@test.my' in text(ana.get('/groups/1'))   # privacy

# Leader only: a member cannot invite, remove or delete
for action in ('delete', 'invite', 'remove/1'):
    assert ben.post(f'/groups/1/{action}').status_code == 403, action

# At most 6 students, waiting invitations count too
for name in ('dan', 'eve', 'fay', 'gus'):
    student(name)
    ana.post('/groups/1/invite', data={'email': f'{name}@test.my'})
assert 'at most 6' in text(ana.post('/groups/1/invite', data={'email': 'cat@test.my'}))

# The leader deletes her account: Ben becomes leader
ana.post('/profile/delete', data={'password': 'password1'})
assert query(database.get_group, 2, 1)['role'] == 'leader'
ben.post('/groups/1/leave')                                                            # last one out
assert query(database._one, 'SELECT * FROM project_groups') is None
assert query(database._one, 'SELECT * FROM group_members') is None

print('check_groups.py: all checks passed')
