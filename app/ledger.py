"""Post each expense into a journal and net the balances."""


class _Journal:
    def __init__(self) -> None:
        self.entries: list[tuple[str, int]] = []
        self.rupees: dict[str, int] = {}

    def note_rupee(self, name: str) -> None:
        self.rupees[name] = self.rupees.get(name, 0) + 1

    def post(self, name: str, paise: int) -> None:
        self.entries.append((name, paise))

    def balances(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for name, paise in self.entries:
            totals[name] = totals.get(name, 0) + paise
        return {name: paise for name, paise in totals.items() if paise}


def _paise(amount: object) -> int:
    whole, frac = str(amount).split(".")
    return int(whole) * 100 + int(frac[:2])


def _shares(journal: _Journal, total: int, participants: list[str]) -> list[int]:
    """Whole rupees each. Leftovers go to the fewest received so far, ties to the earlier name."""
    rupees, paise = divmod(total, 100)
    base, extra = divmod(rupees, len(participants))
    shares = [base * 100 for _ in participants]
    # sorted() is stable, so equal counts keep the expense's own order.
    order = sorted(range(len(participants)), key=lambda i: journal.rupees.get(participants[i], 0))
    for index in order[:extra]:
        shares[index] += 100
        journal.note_rupee(participants[index])
    # Anything under a rupee stays with the first name and is not counted.
    shares[0] += paise
    return shares


def net_balances(expenses: list[dict]) -> dict[str, int]:
    journal = _Journal()
    for expense in expenses:
        participants = [str(person) for person in expense["participants"]]
        total = _paise(expense["amount"])
        shares = _shares(journal, total, participants)
        payer = str(expense["payer"])
        journal.post(payer, total)
        for person, share in zip(participants, shares, strict=True):
            journal.post(person, -share)
    return journal.balances()
