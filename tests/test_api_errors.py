import pytest
from fastapi.testclient import TestClient

from app import routes_expenses
from app.currency_utils import as_money, round_rupees, to_float
from app.main import create_app

PEOPLE = [" Asha ", "Dev"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    return TestClient(create_app(), raise_server_exceptions=False)


@pytest.fixture
def group_id(client):
    return client.post("/groups", json={"name": " Trip ", "participants": PEOPLE}).json()["id"]


def add_expense(client, group_id, **changes):
    body = {"payer": "Dev", "amount": "100.00", "description": "cab"} | changes
    return client.post(f"/groups/{group_id}/expenses", json=body)


def post_raw(client, url, body):
    return client.post(url, content=body, headers={"content-type": "application/json"})


@pytest.mark.parametrize("missing", ["999", "0", "-1", "abc", str(2**63), "9" * 19, "9" * 5000])
def test_missing_group_is_404_on_every_route(client, missing):
    for suffix in ["", "/settlement", "/summary"]:
        assert client.get(f"/groups/{missing}{suffix}").status_code == 404
    assert add_expense(client, missing).status_code == 404


def test_names_are_stored_as_given(client, group_id):
    group = client.get(f"/groups/{group_id}").json()
    assert group == {"id": group_id, "name": " Trip ", "participants": PEOPLE}
    created = add_expense(client, group_id, payer=" Asha ")
    assert created.status_code == 201
    assert created.json()["participants"] == PEOPLE


def test_settlement_and_summary(client, group_id):
    add_expense(client, group_id)
    settlement = client.get(f"/groups/{group_id}/settlement").json()
    assert settlement == {"transfers": [{"from": " Asha ", "to": "Dev", "amount": "50.00"}]}
    summary = client.get(f"/groups/{group_id}/summary")
    assert "pays Dev" in summary.json()["summary"]


@pytest.mark.parametrize(
    "amount",
    [
        "nan", "inf", "-1.00", "0.00", "abc", "", "1", "1.0", "1.005", " 5.00", "5.00\n",
        "Rs5.00", "1e3", "1_000.00", "007.00", "١.00", "1000000000.01", "9" * 400 + ".00",
        5, 5.0, True, None, [1], {},
    ],
)
def test_bad_amount_is_rejected_and_not_stored(client, group_id, amount):
    assert add_expense(client, group_id, amount=amount).status_code == 400
    assert client.get(f"/groups/{group_id}/settlement").json() == {"transfers": []}


@pytest.mark.parametrize("amount", ["0.01", "0.50", "100.00", "1000000000.00"])
def test_good_amount_is_accepted(client, group_id, amount):
    created = add_expense(client, group_id, amount=amount)
    assert created.status_code == 201
    assert created.json()["amount"] == amount


@pytest.mark.parametrize(
    "changes",
    [
        {"payer": "Asha"},
        {"payer": None},
        {"payer": ["Dev"]},
        {"participants": []},
        {"participants": "Dev"},
        {"participants": ["Zed"]},
        {"participants": [1]},
        {"participants": [["Dev"]]},
        {"participants": ["Dev", "Dev"]},
        {"description": 5},
        {"description": 0},
        {"description": []},
    ],
)
def test_bad_expense_is_rejected(client, group_id, changes):
    assert add_expense(client, group_id, **changes).status_code == 400


def test_description_is_optional(client, group_id):
    assert add_expense(client, group_id, description=None).json()["description"] == ""


@pytest.mark.parametrize(
    "body",
    [
        {"participants": ["Dev"]},
        {"name": "  ", "participants": ["Dev"]},
        {"name": 1, "participants": ["Dev"]},
        {"name": "Trip"},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": "Dev"},
        {"name": "Trip", "participants": [" "]},
        {"name": "Trip", "participants": [1]},
        {"name": "Trip", "participants": ["Dev", "Dev"]},
    ],
)
def test_bad_group_is_rejected(client, body):
    assert client.post("/groups", json=body).status_code == 400


@pytest.mark.parametrize(
    "body",
    [
        "{",
        "[NaN]",
        "NaN",
        "[1e400]",
        '["\\ud800"]',
        '{"name": "\\ud800", "participants": ["Dev"]}',
        '{"name": "Trip", "participants": ["\\ud800"]}',
    ],
)
def test_unusable_body_is_never_500(client, body):
    assert post_raw(client, "/groups", body).status_code in (400, 422)


def test_unencodable_description_is_rejected(client, group_id):
    body = '{"payer": "Dev", "amount": "1.00", "description": "\\ud800"}'
    assert post_raw(client, f"/groups/{group_id}/expenses", body).status_code == 400


@pytest.mark.parametrize("crash", [KeyError, ValueError, LookupError, RuntimeError])
def test_real_crashes_are_not_swallowed(client, group_id, monkeypatch, crash):
    def explode(*args):
        raise crash("boom")

    monkeypatch.setattr(routes_expenses, "settle", explode)
    url = f"/groups/{group_id}/settlement"
    assert client.get(url).status_code == 500
    with pytest.raises(crash):
        TestClient(create_app()).get(url)


def test_currency_helpers_keep_their_behaviour():
    assert to_float("Rs 12.50") == 12.5
    assert round_rupees("12.50") == 12.5
    assert as_money("12.5") == "12.50"
    assert as_money(12.5) == 12.5


def test_explicit_participants_keep_their_order(client, group_id):
    created = add_expense(client, group_id, participants=["Dev", " Asha "])
    assert created.status_code == 201
    assert created.json()["participants"] == ["Dev", " Asha "]
