import runpy
import tempfile

from app import config, demo, models
from app.notifications import format_summary

TRANSFERS = [
    {"from": "Dev", "to": "Asha", "amount": "34.00"},
    {"from": "Rhea", "to": "Asha", "amount": "33.00"},
]


def test_database_path_reads_env(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    assert config.database_path() == "splitbill.db"
    monkeypatch.setenv("SPLITBILL_DB", "other.db")
    assert config.database_path() == "other.db"


def test_summary_uses_the_configured_currency(monkeypatch):
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert format_summary("Trip", TRANSFERS[:1]) == "Trip | Dev pays Asha Rs 34.00"
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    assert format_summary("Trip", TRANSFERS[:1]) == "Trip | Dev pays Asha INR 34.00"


def test_summary_of_a_settled_group():
    assert format_summary("Trip", []) == "Trip is settled"


def test_payload_shapes():
    assert models.group_payload(1, "Trip", ("Dev",)) == {
        "id": 1,
        "name": "Trip",
        "participants": ["Dev"],
    }
    assert models.expense_payload(2, "Dev", "1.00", "tea", ("Dev",)) == {
        "id": 2,
        "payer": "Dev",
        "amount": "1.00",
        "description": "tea",
        "participants": ["Dev"],
    }
    assert models.transfer_payload("Dev", "Asha", "1.00") == {
        "from": "Dev",
        "to": "Asha",
        "amount": "1.00",
    }


def test_demo_runs_as_a_script(tmp_path, monkeypatch, capsys):
    # Setting the variable first makes monkeypatch restore it after the demo overwrites it.
    monkeypatch.setenv("SPLITBILL_DB", "unused.db")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    runpy.run_path(demo.__file__, run_name="__main__")
    out = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00\nRhea pays Asha ₹33.00" in out
