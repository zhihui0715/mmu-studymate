"""check_features.py - automatic checks of features.       [OWNER: Kong Fu Sheng and Tan Yu Zhe]

Run before every pull request:  python check_features.py
W5: Tan's task filters (this file starts here). Planner and Insights checks come later.
"""
from routes.tasks import FILTER_KEYS, filter_tasks