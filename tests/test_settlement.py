import pytest

from app.settlement_engine import balances_for, settle

PEOPLE = ["Dev", "Rhea", "Asha"]


def expense(amount, participants=PEOPLE):
    return {"payer": "Asha", "amount": amount, "participants": participants}


def test_leftover_rupee_goes_to_the_first_name():
    transfers = settle([expense("100.00")], PEOPLE)
    assert {item["from"]: item["amount"] for item in transfers} == {"Dev": "34.00", "Rhea": "33.00"}


def test_two_leftover_rupees_go_to_the_first_two_names():
    balances = balances_for([expense("101.00")], PEOPLE)
    assert balances == {"Dev": -34.0, "Rhea": -34.0, "Asha": 68.0}


def test_leftover_follows_the_expense_order():
    balances = balances_for([expense("100.00", ["Rhea", "Dev", "Asha"])], PEOPLE)
    assert balances == {"Dev": -33.0, "Rhea": -34.0, "Asha": 67.0}


@pytest.mark.parametrize("amount", ["100.50", "0.50", "2.00"])
def test_no_money_is_lost(amount):
    balances = balances_for([expense(amount)], PEOPLE)
    assert sum(balances.values()) == pytest.approx(0)


def test_paying_only_for_yourself_creates_no_transfer():
    assert settle([expense("100.00", ["Asha"])], PEOPLE) == []


def test_transfers_follow_member_order():
    assert settle([expense("100.00")], PEOPLE) == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_several_creditors_are_paid_in_member_order():
    members = ["Asha", "Dev", "Rhea", "Meera"]
    expenses = [
        {"payer": "Asha", "amount": "30.00", "participants": ["Rhea"]},
        {"payer": "Dev", "amount": "10.50", "participants": ["Meera"]},
    ]
    assert settle(expenses, members) == [
        {"from": "Rhea", "to": "Asha", "amount": "30.00"},
        {"from": "Meera", "to": "Dev", "amount": "10.50"},
    ]
