"hi""""check_achievements.py - automatic checks of the achievements and the activity log.   [OWNER: Zhi Hui]

Run before every pull request:  python check_achievements.py
"""
from datetime import date, timedelta

import rules

TODAY = date(2026, 11, 20)


# ---------- achievements (W7) ----------
# TODAY is a Friday, so its week is Mon 16 Nov to Sun 22 Nov 2026
def ftask(finished, due='2026-11-20'):
    return {'due': due, 'finished_on': finished}

def got(tasks=(), days=(), today=TODAY):
    return {a['key']: a for a in rules.achievements(list(tasks), list(days), today)}

assert rules.week_start(TODAY) == date(2026, 11, 16) == rules.week_start(date(2026, 11, 22))
assert not any(a['done'] for a in got().values())                                          # new account
assert got([ftask('2026-11-20')])['first']['done']
four = [ftask('2026-11-17')] * 4
assert got(four)['week5']['have'] == 4 and not got(four)['week5']['done']
assert got(four + [ftask('2026-11-22')])['week5']['done']                                  # 5th in one week
assert not got(four + [ftask('2026-11-23')])['week5']['done']                              # Monday = next week
assert got(four + [ftask('2026-11-22')], today=date(2026, 12, 20))['week5']['done']        # stays unlocked
assert got([ftask('2026-11-17')])['early']['done']                                         # 3 days early
assert not got([ftask('2026-11-18')])['early']['done']                                     # only 2
assert got([ftask('2026-11-20')] * 19)['tasks20']['have'] == 19
assert got([ftask('2026-11-20')] * 20)['tasks20']['done']
week = [(TODAY - timedelta(days=i)).isoformat() for i in range(7)]
assert got(days=week)['streak7']['done']
assert got(days=week[1:])['streak7']['have'] == 6                                          # not lost before tonight
assert got(days=week[:3] + week[4:])['streak7']['have'] == 3                               # a missed day breaks it
assert got(days=week[2:])['streak7']['have'] == 0                                          # last entry 2 days ago


# ---------- activity log (W7) ----------
log = [{'action': 'Completed: Quiz', 'created_at': '2026-11-20 14:32'}, {'action': 'Logged in', 'created_at': '2026-11-20 09:05'},
       {'action': 'Logged out', 'created_at': '2026-11-19 22:10'}, {'action': 'Signed up', 'created_at': '2026-11-02 08:00'}]
days = rules.activity_by_day(log, TODAY)
assert [d['label'] for d in days] == ['Today', 'Yesterday', '2 November 2026']
assert days[0]['rows'] == [{'time': '14:32', 'action': 'Completed: Quiz'}, {'time': '09:05', 'action': 'Logged in'}]
assert rules.activity_by_day([], TODAY) == []

print('check_achievements.py: all checks passed')
