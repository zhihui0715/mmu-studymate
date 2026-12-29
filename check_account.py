"""check_account.py - automatic checks of the email code and the activity log.   [OWNER: Zhi Hui]

Run before every pull request:  python check_account.py
It uses its own temporary database, and a fake send_code, so no real email is sent.
"""