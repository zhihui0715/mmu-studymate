"""check_trimester.py - automatic checks of the trimester dates and the files in terms/.   [OWNER: Zhi Hui]

Run before every pull request:  python check_trimester.py
"""
from datetime import date

import rules
from data import TERM_DATES, TERMS

TODAY = date(2026, 11, 20)


# ---------- MMU trimester (W4; W6: 6 dates) ----------
# Term 2630 dates, as the Profile page saves them
t = {'teach_start': date(2026, 11, 9), 'teach_end': date(2027, 2, 14),
     'study_start': date(2027, 2, 15), 'study_end': date(2027, 2, 17),
     'exam_start': date(2027, 2, 18), 'exam_end': date(2027, 3, 7)}
assert rules.week_number(t['teach_start'], date(2026, 11, 16)) == 2     # schedule check: 16 Nov = Week 2
assert rules.week_number(t['teach_start'], date(2026, 12, 1)) == 4
assert rules.teaching_weeks(t) == 14
assert rules.trimester_status(None, TODAY) is None                # no trimester saved
assert rules.trimester_status(t, date(2026, 10, 31))['label'] == 'Trimester starts in 9 days'
assert rules.trimester_status(t, date(2026, 11, 8))['label'] == 'Trimester starts in 1 day'
assert rules.trimester_status(t, date(2026, 11, 9))['label'] == 'Week 1 of 14'
assert rules.trimester_status(t, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert rules.trimester_status(t, date(2027, 2, 15))['label'] == 'Study week'
assert rules.trimester_status(t, date(2027, 2, 17))['label'] == 'Study week'
assert rules.trimester_status(t, date(2027, 2, 18))['label'] == 'Final exams'
assert rules.trimester_status(t, date(2027, 3, 7))['label'] == 'Final exams'
assert rules.trimester_status(t, date(2027, 3, 8))['label'] == 'Trimester ended'

# Own dates with a gap: teaching ends 19 Jul, study week 22-24 Jul, exams from 27 Jul -> the gaps are a break
gap = {'teach_start': date(2026, 6, 1), 'teach_end': date(2026, 7, 19),
       'study_start': date(2026, 7, 22), 'study_end': date(2026, 7, 24),
       'exam_start': date(2026, 7, 27), 'exam_end': date(2026, 7, 31)}
assert rules.trimester_status(gap, date(2026, 7, 19))['label'] == 'Week 7 of 7'
assert rules.trimester_status(gap, date(2026, 7, 20))['label'] == 'Break'
assert rules.trimester_status(gap, date(2026, 7, 23))['label'] == 'Study week'
assert rules.trimester_status(gap, date(2026, 7, 25))['label'] == 'Break'
assert rules.trimester_status(gap, date(2026, 7, 27))['label'] == 'Final exams'

# Dates in the wrong order are refused
assert rules.check_trimester(t) == ''
assert rules.check_trimester(dict(t, teach_end=date(2026, 11, 1))) == 'Teaching must end after Week 1 starts.'
assert rules.check_trimester(dict(t, study_start=date(2027, 2, 14))) == 'The study week must start after teaching ends.'
assert rules.check_trimester(dict(t, study_end=date(2027, 2, 15), study_start=date(2027, 2, 16))) == \
    'The study week cannot end before it starts.'
assert rules.check_trimester(dict(t, exam_start=date(2027, 2, 17))) == 'Exams must start after the study week ends.'
assert rules.check_trimester(dict(t, exam_end=date(2027, 2, 17))) == 'Exams cannot end before they start.'

# W6: no study week (the student unticks "This trimester has a study week"): study dates are None,
# teaching goes straight to exams, and any gap between them is a break
none = dict(t, study_start=None, study_end=None)
assert rules.check_trimester(none) == ''
assert rules.check_trimester(dict(none, exam_start=date(2027, 2, 14))) == 'Exams must start after teaching ends.'
assert rules.trimester_status(none, date(2027, 2, 14))['label'] == 'Week 14 of 14'
assert rules.trimester_status(none, date(2027, 2, 15))['label'] == 'Break'      # 15-17 Feb: no study week now
assert rules.trimester_status(none, date(2027, 2, 18))['label'] == 'Final exams'
straight = dict(none, exam_start=date(2027, 2, 15))                           # exams the day after teaching
assert rules.check_trimester(straight) == ''
assert rules.trimester_status(straight, date(2027, 2, 15))['label'] == 'Final exams'

# Every term file in terms/ has its dates in the right order (a broken new file is caught here).
# A term without a study week leaves study_start and study_end as "".
for code, term in TERMS.items():
    days = {f: date.fromisoformat(term[f]) if term[f] else None for f in TERM_DATES}
    assert term['code'] == code and term['name'], code
    assert rules.check_trimester(days) == '', (code, rules.check_trimester(days))
assert TERMS['2630']['teach_start'] == '2026-11-09'
assert list(TERMS)[0] == '2630'                                   # newest term first in the list

print('check_trimester.py: all checks passed')
