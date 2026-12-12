from app.currency_utils import as_money, round_rupees


def split_shares(amount, count):
    """Split in whole rupees. Leftover rupees go to the earlier names, then any paise."""
    rupees, paise = divmod(round(amount * 100), 100)
    base, extra = divmod(rupees, count)
    shares = [float(base + (index < extra)) for index in range(count)]
    shares[extra] = round(shares[extra] + paise / 100, 2)
    return shares


def balances_for(expenses, members):
    balances = {member: 0.0 for member in members}
    for expense in expenses:
        amount = round_rupees(expense["amount"])
        participants = expense["participants"] or list(members)
        shares = split_shares(amount, len(participants))
        balances[expense["payer"]] = round(balances[expense["payer"]] + amount, 2)
        for person, share in zip(participants, shares):
            balances[person] = round(balances[person] - share, 2)
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = sorted(
        ((round(-amount, 2), name) for name, amount in balances.items() if amount < -0.001)
    )
    creditors = sorted(
        ((round(amount, 2), name) for name, amount in balances.items() if amount > 0.001)
    )
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = round(min(owed, due), 2)
        rendered = as_money(paid)
        if not isinstance(rendered, str):
            rendered = f"{rendered:.2f}"
        transfers.append({"from": debtor, "to": creditor, "amount": rendered})
        owed = round(owed - paid, 2)
        due = round(due - paid, 2)
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers
