"""check_features.py - automatic checks of features.       [OWNER: Kong Fu Sheng and Tan Yu Zhe]

Run before every pull request:  python check_features.py
W5: Tan's task filters (this file starts here). W6: Tan's MMU subject list (subject_lists/mmu_subjects.json).
Planner and Insights checks come later.
"""
import re

from data import MMU_SUBJECTS
from routes.tasks import FILTER_KEYS, filter_tasks


# ---------- [OWNER: Tan Yu Zhe] task filters (W5) ----------
TASKS = [
    {'name': 'Lab 3 report', 'description': 'circuits', 'subject_id': 1, 'priority': 'High',
     'type': 'Assignment', 'status': 'todo'},
    {'name': 'Quiz 2', 'description': '', 'subject_id': 2, 'priority': 'Low', 'type': 'Quiz', 'status': 'done'},
    {'name': 'Read chapter 4', 'description': 'lab notes', 'subject_id': 1, 'priority': 'Low',
     'type': 'Study task', 'status': 'prog'},
]
NO_FILTER = {key: '' for key in FILTER_KEYS}


def names(**chosen):
    """Names of the tasks left after the chosen filters, e.g. names(subject='1')."""
    return [t['name'] for t in filter_tasks(TASKS, {**NO_FILTER, **chosen})]


assert names() == ['Lab 3 report', 'Quiz 2', 'Read chapter 4']           # no filter: everything
assert names(subject='1') == ['Lab 3 report', 'Read chapter 4']           # schedule check: one subject only
assert names(q='LAB') == ['Lab 3 report', 'Read chapter 4']               # name or description, any case
assert names(priority='Low', status='done') == ['Quiz 2']                 # filters work together
assert names(type='Exam') == []


# ---------- [OWNER: Tan Yu Zhe] MMU subject list (W6) ----------
# subject_lists/mmu_subjects.json holds the 14 Foundation in Computing subjects, each once.
codes = [s['code'] for s in MMU_SUBJECTS]
assert len(codes) == 14 and len(set(codes)) == 14, codes
assert 'CSP1123' in codes                                                  # Mini IT Project
# Every subject passes the same rules as the Add subject form (a broken new entry is caught here)
for s in MMU_SUBJECTS:
    assert s['code'] and s['name'] and s['lecturer'], s
    assert 0.1 <= s['weight'] <= 3, s
    assert re.fullmatch(r'#[0-9a-fA-F]{6}', s['color']), s

print('check_features.py: all checks passed')
