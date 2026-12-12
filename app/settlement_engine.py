from app.ledger import net_balances
from app.models import transfer_payload


def _money(paise: int) -> str:
    rupees, rest = divmod(paise, 100)
    return f"{rupees}.{rest:02d}"


def settle(expenses, members):
    """Match debtors to creditors, both taken in the group's member order."""
    balances = net_balances(expenses)
    debtors = [(-balances[name], name) for name in members if balances.get(name, 0) < 0]
    creditors = [(balances[name], name) for name in members if balances.get(name, 0) > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, _money(paid)))
        debtors[i] = (owed - paid, debtor)
        creditors[j] = (due - paid, creditor)
        if owed == paid:
            i += 1
        if due == paid:
            j += 1
    return transfers
