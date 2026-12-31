"""rules/trimester.py - which part of the trimester a day is in.   [OWNER: Zhi Hui]

No Flask and no database here, just Python.
"""

# The student picks a term or types the dates on Profile, so nothing here goes out of date
# when MMU changes its calendar.
# `t` = {'teach_start', 'teach_end', 'study_start', 'study_end', 'exam_start', 'exam_end'}, all date
# objects (app.py builds it). Days between these ranges (if any) count as a break.
# W6: the study week is optional. No study week = study_start and study_end are None, and teaching
# goes straight to exams.


def teaching_weeks(t):
    """14 for a normal MMU trimester. A part week at the end counts as a week."""
    return ((t['teach_end'] - t['teach_start']).days + 7) // 7


def week_number(start, day):
    """Week 1 = days 0-6, Week 2 = days 7-13 ...  (// = whole-number division)."""
    return (day - start).days // 7 + 1


def check_trimester(t):
    """'' if the dates are in the right order, otherwise the message to show."""
    if not t['teach_start'] < t['teach_end']:
        return 'Teaching must end after Week 1 starts.'
    if t['study_start'] is None:                     # W6: no study week
        if not t['teach_end'] < t['exam_start']:
            return 'Exams must start after teaching ends.'
    elif not t['teach_end'] < t['study_start']:
        return 'The study week must start after teaching ends.'
    elif not t['study_start'] <= t['study_end']:
        return 'The study week cannot end before it starts.'
    elif not t['study_end'] < t['exam_start']:
        return 'Exams must start after the study week ends.'
    if not t['exam_start'] <= t['exam_end']:
        return 'Exams cannot end before they start.'
    return ''


def trimester_phase(t, day):
    """Which part of the trimester `day` is in: before / teaching / study / break / exam / ended."""
    if day < t['teach_start']:
        return 'before'
    if day <= t['teach_end']:
        return 'teaching'
    if t['study_start'] and t['study_start'] <= day <= t['study_end']:   # W6: skipped when there is no study week
        return 'study'
    if day < t['exam_start']:
        return 'break'
    return 'exam' if day <= t['exam_end'] else 'ended'


PHASE_LABELS = {'study': 'Study week', 'break': 'Break', 'exam': 'Final exams', 'ended': 'Trimester ended'}


def trimester_status(t, today):
    """Where today is in the trimester. None if no dates are saved."""
    if t is None:
        return None
    weeks = teaching_weeks(t)
    phase = trimester_phase(t, today)
    if phase == 'before':
        days = (t['teach_start'] - today).days
        return {'label': f"Trimester starts in {days} day{'s' if days != 1 else ''}", 'percent': 0,
                'phase': phase, 'weeks': weeks}
    if phase == 'teaching':
        week = week_number(t['teach_start'], today)
        return {'label': f"Week {week} of {weeks}", 'percent': week / weeks * 100,
                'phase': phase, 'week': week, 'weeks': weeks}
    return {'label': PHASE_LABELS[phase], 'percent': 100, 'phase': phase, 'weeks': weeks}
