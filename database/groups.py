"""database/groups.py - group projects: groups, members and invitations.   [OWNER: Zhi Hui]"""
from database.connection import _all, _now, _one, get_db

TABLES = """
CREATE TABLE IF NOT EXISTS project_groups (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

-- Who is in which group. One row per student per group (PRIMARY KEY), so nobody is invited twice.
CREATE TABLE IF NOT EXISTS group_members (
    group_id  INTEGER NOT NULL REFERENCES project_groups(id) ON DELETE CASCADE,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role      TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('leader', 'member')),
    status    TEXT NOT NULL DEFAULT 'invited' CHECK (status IN ('invited', 'joined')),
    PRIMARY KEY (group_id, user_id)
);
"""


# Every page function first calls get_group(user_id, group_id): it only finds groups you have JOINED,
# so the other functions here only need the group id.

def create_group(user_id, name):
    """Saves a new group. The student who creates it is its leader. Returns the group id."""
    db = get_db()
    group_id = db.execute('INSERT INTO project_groups (name, created_at) VALUES (?, ?)', (name, _now())).lastrowid
    db.execute("INSERT INTO group_members (group_id, user_id, role, status) VALUES (?, ?, 'leader', 'joined')",
               (group_id, user_id))
    db.commit()
    return group_id


def list_groups(user_id):
    """The groups you have joined, with your role and how many members each one has."""
    return _all("""
        SELECT p.*, me.role,
               (SELECT COUNT(*) FROM group_members WHERE group_id = p.id AND status = 'joined') AS members
        FROM project_groups p JOIN group_members me ON me.group_id = p.id
        WHERE me.user_id = ? AND me.status = 'joined' ORDER BY p.id DESC""", (user_id,))


def get_group(user_id, group_id):
    """One group with your role in it, only if you have joined it. None otherwise."""
    return _one("""
        SELECT p.*, me.role FROM project_groups p JOIN group_members me ON me.group_id = p.id
        WHERE p.id = ? AND me.user_id = ? AND me.status = 'joined'""", (group_id, user_id))


def delete_group(group_id):
    """ON DELETE CASCADE also deletes its members."""
    db = get_db()
    db.execute('DELETE FROM project_groups WHERE id = ?', (group_id,))
    db.commit()


def list_invites(user_id):
    """Invitations waiting for your answer, with the leader's name."""
    return _all("""
        SELECT p.id, p.name, u.name AS leader
        FROM group_members me
        JOIN project_groups p ON p.id = me.group_id
        JOIN group_members l ON l.group_id = p.id AND l.role = 'leader'
        JOIN users u ON u.id = l.user_id
        WHERE me.user_id = ? AND me.status = 'invited' ORDER BY p.id""", (user_id,))


def list_members(group_id):
    """Everyone in the group, the leader first. status 'invited' = has not answered yet."""
    return _all("""
        SELECT u.id, u.name, u.email, m.role, m.status FROM group_members m JOIN users u ON u.id = m.user_id
        WHERE m.group_id = ? ORDER BY m.role = 'leader' DESC, m.status = 'joined' DESC, m.rowid""", (group_id,))


def add_invite(group_id, user_id):
    db = get_db()
    db.execute('INSERT INTO group_members (group_id, user_id) VALUES (?, ?)', (group_id, user_id))
    db.commit()


def accept_invite(group_id, user_id):
    db = get_db()
    db.execute("UPDATE group_members SET status = 'joined' WHERE group_id = ? AND user_id = ?", (group_id, user_id))
    db.commit()


def remove_member(group_id, user_id):
    """Declined, removed or left."""
    db = get_db()
    db.execute('DELETE FROM group_members WHERE group_id = ? AND user_id = ?', (group_id, user_id))
    db.commit()


def leave_group(group_id, user_id):
    """Leaves the group. When the leader leaves, the next member becomes leader.
    When nobody is left, the group is deleted."""
    was_leader = get_group(user_id, group_id)['role'] == 'leader'
    remove_member(group_id, user_id)
    if was_leader:
        joined = [m for m in list_members(group_id) if m['status'] == 'joined']
        if joined:
            db = get_db()
            db.execute("UPDATE group_members SET role = 'leader' WHERE group_id = ? AND user_id = ?",
                       (group_id, joined[0]['id']))
            db.commit()
        else:
            delete_group(group_id)
