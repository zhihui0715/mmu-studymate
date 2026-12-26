"""routes/ - the pages of StudyMate, one file per feature area. Each member adds their blueprint here."""
from routes.account import bp as account_bp     # Zhi Hui
from routes.journal import bp as journal_bp     # Kong
from routes.subjects import bp as subjects_bp   # Tan
from routes.dashboard import bp as dashboard_bp # Kong (W3)
from routes.tasks import bp as tasks_bp         # Tan (W3)
from routes.insights import bp as insights_bp   # Kong (W7)
from routes.achievements import bp as achievements_bp   # Zhi Hui (W7)
from routes.activity import bp as activity_bp   # Zhi Hui (W7)

ALL_BLUEPRINTS = [account_bp, dashboard_bp, subjects_bp, tasks_bp, journal_bp, insights_bp, achievements_bp,
                  activity_bp]
