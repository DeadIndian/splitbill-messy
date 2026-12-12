import sqlite3

import pytest

from app import db

HUGE_IDS = [2**63, -(2**63) - 1, 10**30]


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setenv("SPLITBILL_DB", str(path))
    return path


@pytest.fixture
def opened(monkeypatch):
    """Record every connection the module opens."""
    connections = []
    real_connect = sqlite3.connect

    def connect(*args, **kwargs):
        connections.append(real_connect(*args, **kwargs))
        return connections[-1]

    monkeypatch.setattr(db.sqlite3, "connect", connect)
    return connections


def is_closed(conn):
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def count(table):
    conn = db.get_conn()
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    finally:
        conn.close()


@pytest.mark.parametrize("text", ["O'Brien", "x'); DROP TABLE members; --", 'a "b" ?'])
def test_text_is_stored_as_given(text):
    group_id = db.insert_group(text, [text, "Dev"])
    expense_id = db.insert_expense(group_id, text, "10.00", text, [text])

    assert db.get_group(group_id) == {"id": group_id, "name": text, "participants": [text, "Dev"]}
    assert db.list_expenses(group_id) == [
        {
            "id": expense_id,
            "payer": text,
            "amount": "10.00",
            "description": text,
            "participants": [text],
        }
    ]


def test_group_id_is_not_read_as_sql():
    group_id = db.insert_group("Trip", ["Dev"])
    db.insert_expense(group_id, "Dev", "1.00", "tea", ["Dev"])

    assert db.get_group("0 OR 1=1") is None
    assert db.list_expenses("0 OR 1=1") == []


def test_missing_group():
    assert db.get_group(99) is None
    assert db.list_expenses(99) == []


@pytest.mark.parametrize("group_id", HUGE_IDS)
def test_huge_group_id_is_not_found(group_id):
    assert db.get_group(group_id) is None
    assert db.list_expenses(group_id) == []


def test_every_connection_is_closed(opened):
    group_id = db.insert_group("Trip", ["Dev"])
    db.insert_expense(group_id, "Dev", "1.00", "tea", ["Dev"])
    db.get_group(group_id)
    db.get_group(99)
    db.get_group(10**30)
    db.list_expenses(group_id)
    db.list_expenses(10**30)

    assert opened
    assert all(is_closed(conn) for conn in opened)


def test_failed_group_insert_leaves_nothing_behind(opened):
    # object() cannot be bound, so the second member insert fails part way through.
    with pytest.raises(sqlite3.Error):
        db.insert_group("Trip", ["Dev", object()])

    assert all(is_closed(conn) for conn in opened)
    assert count("groups") == 0
    assert count("members") == 0
    assert db.insert_group("Again", ["Dev"])


def test_failed_expense_insert_leaves_nothing_behind(opened):
    group_id = db.insert_group("Trip", ["Dev"])
    with pytest.raises(sqlite3.Error):
        db.insert_expense(group_id, "Dev", "1.00", "tea", ["Dev", object()])

    assert all(is_closed(conn) for conn in opened)
    assert count("expenses") == 0
    assert count("expense_shares") == 0
    assert db.insert_expense(group_id, "Dev", "1.00", "tea", ["Dev"])


def test_connection_is_closed_when_schema_setup_fails(database, opened):
    database.write_bytes(b"this is not a sqlite database" * 10)

    with pytest.raises(sqlite3.DatabaseError):
        db.get_conn()

    assert all(is_closed(conn) for conn in opened)


def test_db_path_is_the_fallback(tmp_path, monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "fallback.db"))

    db.insert_group("Trip", ["Dev"])

    assert (tmp_path / "fallback.db").exists()


def test_splitbill_db_wins_over_db_path(database, tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "fallback.db"))

    db.insert_group("Trip", ["Dev"])

    assert database.exists()
    assert not (tmp_path / "fallback.db").exists()
