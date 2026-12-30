"""data.py - fixed lists that never change while the app runs.

Kong or Tan needs a change here? Tell Zhi Hui.
W6: MMU terms and subject lists moved out of this file into JSON files (terms/, subject_lists/),
    so a new term or subject list is a new file, not a code change.
"""
import json                                 # built-in: reads .json files
from pathlib import Path                    # built-in: folders and files

HERE = Path(__file__).parent                # the project folder


def load_json_folder(folder):
    """Every .json file in `folder` as {file name without .json: its content}."""
    return {path.stem: json.loads(path.read_text(encoding='utf-8'))
            for path in sorted((HERE / folder).glob('*.json'))}


# ---------- journal moods ----------
MOODS = ['Rough', 'Meh', 'Okay', 'Good', 'Great']           # mood 1 to 5
MOOD_FACES = ['😞', '😕', '🙂', '😄', '🤩']


# ---------- known MMU subjects (W6) ----------
# subject_lists/mmu_subjects.json: [{"code", "name", "lecturer", "weight", "color"}, ...]
# The "Add one MMU subject" list. A subject that is not in it, the student types by hand.
# A new MMU subject = one more entry in the file, no code change.
MMU_SUBJECTS = json.loads((HERE / 'subject_lists' / 'mmu_subjects.json').read_text(encoding='utf-8'))

# W3: the only values the task form accepts
TASK_TYPES = ['Assignment', 'Quiz', 'Test', 'Exam', 'Presentation', 'Project', 'Study task']
PRIORITIES = ['Low', 'Medium', 'High', 'Critical']

# Kanban columns in order (the tasks.status values) and the names shown. Used by the board from W4.
COLUMNS = ['todo', 'prog', 'done']
COLUMN_NAMES = {'todo': 'To do', 'prog': 'In progress', 'done': 'Completed'}


# ---------- MMU terms (W4, moved to JSON in W6) ----------
# One file per term in terms/, e.g. 2630.json, with code, name and the 6 dates in TERM_DATES.
# Copy the dates from the MMU Academic Calendar. They only FILL IN the Profile date boxes when the
# student types that name; any other name (e.g. 2710) is typed with its own dates. No dropdown.
TERM_DATES = ('teach_start', 'teach_end', 'study_start', 'study_end', 'exam_start', 'exam_end')
TERMS = dict(sorted(load_json_folder('terms').items(), reverse=True))   # newest term first

# W6: official MMU pages, linked on Profile and Subjects for students who do not know their dates or
# subjects. These page addresses stay the same every year; MMU puts the new year's PDF on them.
MMU_LINKS = {
    'calendar': 'https://www.mmu.edu.my/academic-calendar/',                 # Academic Calendar (ARO)
    'structure': 'https://www.mmu.edu.my/fci/foundation-program-structure/', # FCI Foundation programme structure, per intake
}

# W8: the theme colours on Profile, all from MMU. key: (name shown, main colour, text colour on top of it)
THEMES = {
    'bee': ('MMU Bee green', '#00ff9c', '#04140c'),    # the light ring of the MMU bee (default)
    'blue': ('MMU blue', '#034da2', '#ffffff'),        # the blue of the MMU logo
    'red': ('MMU red', '#ed1b24', '#ffffff'),          # the red of the MMU logo
}
