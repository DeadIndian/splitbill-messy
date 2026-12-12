import pytest

from app.ledger import net_balances
from app.settlement_engine import settle

PEOPLE = ["Dev", "Rhea", "Asha"]


def expense(amount, participants=PEOPLE):
    return {"payer": "Asha", "amount": amount, "participants": participants}


def test_leftover_rupee_goes_to_the_first_name():
    transfers = settle([expense("100.00")], PEOPLE)
    assert {item["from"]: item["amount"] for item in transfers} == {"Dev": "34.00", "Rhea": "33.00"}


def test_two_leftover_rupees_go_to_the_first_two_names():
    balances = net_balances([expense("101.00")])
    assert balances == {"Dev": -3400, "Rhea": -3400, "Asha": 6800}


def test_leftover_follows_the_expense_order():
    balances = net_balances([expense("100.00", ["Rhea", "Dev", "Asha"])])
    assert balances == {"Dev": -3300, "Rhea": -3400, "Asha": 6700}


@pytest.mark.parametrize("amount", ["100.50", "0.50", "2.00"])
def test_no_money_is_lost(amount):
    assert sum(net_balances([expense(amount)]).values()) == 0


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


def test_leftover_goes_to_whoever_has_received_fewest():
    balances = net_balances([expense("100.00"), expense("100.00")])
    assert balances == {"Dev": -6700, "Rhea": -6700, "Asha": 13400}


def test_paise_do_not_count_as_a_leftover_rupee():
    pair = ["Dev", "Rhea"]
    balances = net_balances([expense("0.50", pair), expense("3.00", pair)])
    assert balances == {"Dev": -250, "Rhea": -100, "Asha": 350}
