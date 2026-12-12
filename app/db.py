import os
import sqlite3
from contextlib import contextmanager

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS members (
        group_id INTEGER,
        name TEXT,
        position INTEGER
    )""",
    """CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER,
        payer TEXT,
        amount TEXT,
        description TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS expense_shares (
        expense_id INTEGER,
        name TEXT,
        position INTEGER
    )""",
)


def get_conn():
    """Open the database and ensure the schema exists. The caller must close it."""
    path = os.getenv("SPLITBILL_DB", os.getenv("DB_PATH", "splitbill.db"))
    conn = sqlite3.connect(path)
    try:
        conn.row_factory = sqlite3.Row
        for statement in SCHEMA:
            conn.execute(statement)
    except BaseException:
        conn.close()
        raise
    return conn


@contextmanager
def _transaction():
    """Commit on success, roll back on error, and always close."""
    conn = get_conn()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def insert_group(name, participants):
    with _transaction() as conn:
        group_id = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,)).lastrowid
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            [(group_id, person, index) for index, person in enumerate(participants)],
        )
    return group_id


def get_group(group_id):
    try:
        with _transaction() as conn:
            row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (group_id,)).fetchone()
            if row is None:
                return None
            members = conn.execute(
                "SELECT name FROM members WHERE group_id = ? ORDER BY position", (group_id,)
            ).fetchall()
    except OverflowError:  # beyond SQLite's 64-bit integers, so no such group
        return None
    participants = [item["name"] for item in members]
    return {"id": row["id"], "name": row["name"], "participants": participants}


def insert_expense(group_id, payer, amount, description, participants):
    with _transaction() as conn:
        expense_id = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        ).lastrowid
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            [(expense_id, person, index) for index, person in enumerate(participants)],
        )
    return expense_id


def list_expenses(group_id):
    try:
        with _transaction() as conn:
            rows = conn.execute(
                "SELECT id, payer, amount, description FROM expenses "
                "WHERE group_id = ? ORDER BY id",
                (group_id,),
            ).fetchall()
            return [_expense(conn, row) for row in rows]
    except OverflowError:  # beyond SQLite's 64-bit integers, so no such group
        return []


def _expense(conn, row):
    shares = conn.execute(
        "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position", (row["id"],)
    ).fetchall()
    return {
        "id": row["id"],
        "payer": row["payer"],
        "amount": row["amount"],
        "description": row["description"],
        "participants": [share["name"] for share in shares],
    }
