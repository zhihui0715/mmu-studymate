"""rules/ - the rules and calculations of StudyMate, one file per feature.   [OWNER: Zhi Hui]

This file joins them, so every page writes rules.task_score(...), whatever file it is in.
(Before Week 8 this was one file, game.py.)
"""
# "import *" = take every function of that file
from rules.workload import *                # Kong
from rules.planner import *                 # Kong
from rules.insights import *                # Kong
from rules.deadlines import *               # Tan
from rules.trimester import *               # Zhi Hui
from rules.achievements import *            # Zhi Hui
from rules.activity import *                # Zhi Hui
from rules.email_code import *              # Zhi Hui
from rules.groups import *                  # Zhi Hui
