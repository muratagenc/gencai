# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Exact IEEE decimal128 Money, Qty, and Duration primitives (D-008, D-018).

Rule 2 note: this module is generic and self-contained (Python 3.10+ stdlib only).
It is a copy candidate for ~/swhouse/libs/sharedlib (D-018); gencai never imports sharedlib.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext

# IEEE decimal128 precision (34 significant digits, SPEC §5).
DECIMAL128_PREC = 34

CURRENCY_SCALE: dict[str, int] = {
    "USD": 2,
    "EUR": 2,
    "GBP": 2,
    "JPY": 0,
}

CURRENCY_SYMBOL: dict[str, str] = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
}

CURRENCY_NAME: dict[str, str] = {
    "USD": "dollars",
    "EUR": "euros",
    "GBP": "pounds",
    "JPY": "yen",
}

ROUNDING_MODES: dict[str, str] = {
    "half_even": ROUND_HALF_EVEN,
    "half_up": ROUND_HALF_UP,
    "down": ROUND_DOWN,
}


def _d128() -> Context:
    return Context(prec=DECIMAL128_PREC)


def _quant_for(currency: str) -> Decimal:
    scale = CURRENCY_SCALE.get(currency, 2)
    return Decimal(10) ** (-scale)


@dataclass(frozen=True)
class Money:
    """Exact decimal amount tagged with an ISO currency code."""
    amount: Decimal
    currency: str = "USD"

    @classmethod
    def from_str(cls, text: str, currency: str = "USD") -> Money:
        return cls(Decimal(text), currency)

    def settle(self, mode: str = "half_even") -> Money:
        if mode not in ROUNDING_MODES:
            raise ValueError(f"unknown rounding mode: {mode!r}")
        q = _quant_for(self.currency)
        with localcontext(_d128()):
            rounded = self.amount.quantize(q, rounding=ROUNDING_MODES[mode])
        return Money(rounded, self.currency)

    def is_settled(self) -> bool:
        q = _quant_for(self.currency)
        with localcontext(_d128()):
            return self.amount == self.amount.quantize(q, rounding=ROUND_HALF_EVEN)

    def __add__(self, other: object) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        with localcontext(_d128()):
            return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: object) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        with localcontext(_d128()):
            return Money(self.amount - other.amount, self.currency)

    def __neg__(self) -> Money:
        return Money(-self.amount, self.currency)

    def mul_scalar(self, factor: int | float | Decimal) -> Money:
        dec = factor if isinstance(factor, Decimal) else Decimal(str(factor))
        with localcontext(_d128()):
            return Money(self.amount * dec, self.currency)

    def percent_of(self, pct: Decimal) -> Money:
        with localcontext(_d128()):
            return Money(self.amount * pct / Decimal(100), self.currency)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return False
        return self.currency == other.currency and self.amount == other.amount

    def __lt__(self, other: Money) -> bool:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        return self.amount <= other.amount

    def __gt__(self, other: Money) -> bool:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        return self.amount > other.amount

    def __ge__(self, other: Money) -> bool:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        return self.amount >= other.amount

    def format_display(self) -> str:
        """Display as half-even settled value without mutating stored precision (SPEC §5)."""
        settled = self.settle("half_even").amount
        sym = CURRENCY_SYMBOL.get(self.currency, self.currency + " ")
        if settled < 0:
            return f"-{sym}{-settled}"
        return f"{sym}{settled}"

    def __str__(self) -> str:
        return self.format_display()


def split_money(value: Money, n: int) -> list[Money]:
    """Split a settled Money value into n parts by largest remainder (SPEC §5, D-008).

    Algorithm: split |value| in minor units so remainder minor units go to the first parts
    in order, then reapply the sign of value. Guarantees sum(parts) == value and
    max(parts) - min(parts) <= 1 minor unit for positive and negative amounts alike.
    """
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        raise ValueError("split count n must be a positive integer")
    if not value.is_settled():
        raise ValueError("split requires a settled Money value")
    scale = CURRENCY_SCALE.get(value.currency, 2)
    unit = Decimal(10) ** (-scale)
    factor = 10 ** scale
    sign = -1 if value.amount < 0 else 1
    with localcontext(_d128()):
        minor_abs = int((abs(value.amount) * factor).to_integral_exact())
        base, rem = divmod(minor_abs, n)
        parts: list[Money] = []
        for i in range(n):
            minor = base + (1 if i < rem else 0)
            amt = (Decimal(sign * minor) * unit).quantize(unit)
            parts.append(Money(amt, value.currency))
    return parts


@dataclass(frozen=True)
class Quantity:
    """Typed unit quantity (e.g. `3 shares`, `200 days`)."""
    amount: int | float
    unit: str

    def __add__(self, other: object) -> Quantity:
        if not isinstance(other, Quantity) or other.unit != self.unit:
            return NotImplemented
        return Quantity(self.amount + other.amount, self.unit)

    def __sub__(self, other: object) -> Quantity:
        if not isinstance(other, Quantity) or other.unit != self.unit:
            return NotImplemented
        return Quantity(self.amount - other.amount, self.unit)

    def __neg__(self) -> Quantity:
        return Quantity(-self.amount, self.unit)

    def mul_scalar(self, factor: int | float) -> Quantity:
        return Quantity(self.amount * factor, self.unit)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Quantity):
            return False
        return self.unit == other.unit and self.amount == other.amount

    def __lt__(self, other: Quantity) -> bool:
        if self.unit != other.unit:
            raise ValueError(f"unit mismatch: {self.unit} vs {other.unit}")
        return self.amount < other.amount

    def __le__(self, other: Quantity) -> bool:
        if self.unit != other.unit:
            raise ValueError(f"unit mismatch: {self.unit} vs {other.unit}")
        return self.amount <= other.amount

    def __gt__(self, other: Quantity) -> bool:
        if self.unit != other.unit:
            raise ValueError(f"unit mismatch: {self.unit} vs {other.unit}")
        return self.amount > other.amount

    def __ge__(self, other: Quantity) -> bool:
        if self.unit != other.unit:
            raise ValueError(f"unit mismatch: {self.unit} vs {other.unit}")
        return self.amount >= other.amount

    def __str__(self) -> str:
        return f"{self.amount} {self.unit}"
