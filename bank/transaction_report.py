"""Customer transaction report component: lists a customer's transactions."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Iterable, List, Optional


@dataclass(frozen=True)
class ReportTransaction:
    reference: str
    type: str  # DEPOSIT, WITHDRAWAL, TRANSFER, REVERSAL
    amount: Decimal  # signed: positive = credit, negative = debit
    account_id: str
    date: str  # ISO-8601 string; sorts chronologically
    description: str = ""


@dataclass
class CustomerTransactionReport:
    customer_id: str
    name: str
    transactions: List[ReportTransaction] = field(default_factory=list)

    @property
    def total_credits(self) -> Decimal:
        return sum((t.amount for t in self.transactions if t.amount > 0), Decimal("0"))

    @property
    def total_debits(self) -> Decimal:
        return sum((-t.amount for t in self.transactions if t.amount < 0), Decimal("0"))

    @property
    def net(self) -> Decimal:
        return self.total_credits - self.total_debits

    def render(self) -> str:
        lines = [
            f"Transaction Report: {self.customer_id} ({self.name})",
            f"Transactions: {len(self.transactions)}",
        ]
        for t in self.transactions:
            lines.append(
                f"  {t.date:<20} {t.reference:<20} {t.type:<10} "
                f"{t.account_id:<12} {t.amount:>14.2f}"
            )
        lines.append(f"Total credits: {self.total_credits:.2f}")
        lines.append(f"Total debits: {self.total_debits:.2f}")
        lines.append(f"Net: {self.net:.2f}")
        return "\n".join(lines)


def build_transaction_report(
    customer_id: str,
    name: str,
    transactions: Iterable[ReportTransaction],
    account_id: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> CustomerTransactionReport:
    """Build a report sorted by date, optionally filtered by account and date range.

    `start` and `end` are inclusive ISO-8601 strings.
    """
    if not customer_id:
        raise ValueError("customer_id is required")
    if not name:
        raise ValueError("name is required")
    if start and end and start > end:
        raise ValueError("start must not be after end")
    selected = [
        t for t in transactions
        if (account_id is None or t.account_id == account_id)
        and (start is None or t.date >= start)
        and (end is None or t.date <= end)
    ]
    selected.sort(key=lambda t: (t.date, t.reference))
    return CustomerTransactionReport(customer_id, name, selected)
