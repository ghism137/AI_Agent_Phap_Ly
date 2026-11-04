"""Vietnamese number formats for tool answers, applied by code (the LLM never writes these numbers)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def money(value: str) -> str:
    """Round to the đồng and group thousands with dots: '82191.78' -> '82.192'."""
    return f"{Decimal(value).quantize(Decimal('1'), ROUND_HALF_UP):,}".replace(",", ".")


def number(value: str) -> str:
    """Up to 2 decimals with a decimal comma: '5.8333' -> '5,83', '13' -> '13'."""
    rounded = Decimal(value).quantize(Decimal("0.01"), ROUND_HALF_UP).normalize()
    return format(rounded, "f").replace(".", ",")


def percent(rate: Decimal) -> str:
    return format((rate * 100).normalize(), "f")
