"""Salary extraction. Requires an explicit currency and an explicit period, otherwise None."""

from __future__ import annotations

import re
from decimal import Decimal

from app.extraction.types import JobText, SalaryFinding

_CURRENCY = r"(?:US\$|CA\$|C\$|AU\$|A\$|NZ\$|\$|\u00a3|\u20ac|\u20b9|USD|GBP|EUR|INR|CAD|AUD)"
_AMOUNT = r"(?:\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
_THOUSANDS = r"[kK](?![A-Za-z])"
_SEPARATOR = r"\s*(?:-|\u2013|\u2014|to)\s*"
_TAIL = r"(?:\s*(?:/|per|a|an|every)\s*|\s+)"
_PERIOD = r"(?i:annum|annually|yearly|year|yr|monthly|month|hourly|hour|hr|week)"

_SALARY = re.compile(
    rf"(?<![A-Za-z])(?P<c1>{_CURRENCY})\s?"
    rf"(?P<a1>{_AMOUNT})(?P<k1>{_THOUSANDS})?"
    rf"(?:{_SEPARATOR}(?P<c2>{_CURRENCY})?\s?(?P<a2>{_AMOUNT})(?P<k2>{_THOUSANDS})?)?"
    rf"{_TAIL}(?P<period>{_PERIOD})\b"
)

_CURRENCY_CODES: dict[str, str] = {
    "US$": "USD",
    "$": "USD",
    "USD": "USD",
    "CA$": "CAD",
    "C$": "CAD",
    "CAD": "CAD",
    "AU$": "AUD",
    "A$": "AUD",
    "AUD": "AUD",
    "NZ$": "NZD",
    "\u00a3": "GBP",
    "GBP": "GBP",
    "\u20ac": "EUR",
    "EUR": "EUR",
    "\u20b9": "INR",
    "INR": "INR",
}
_PERIODS: dict[str, str] = {
    "annum": "year",
    "annually": "year",
    "yearly": "year",
    "year": "year",
    "yr": "year",
    "monthly": "month",
    "month": "month",
    "hourly": "hour",
    "hour": "hour",
    "hr": "hour",
}
_MAX_AMOUNT = Decimal("10000000000")  # the salary columns are NUMERIC(12,2)


def _amount(digits: str, thousands: str | None) -> Decimal:
    value = Decimal(digits.replace(",", ""))
    return value * 1000 if thousands else value


def _to_finding(match: re.Match[str]) -> SalaryFinding | None:
    period = _PERIODS.get(match.group("period").lower())
    currency = _CURRENCY_CODES.get(match.group("c1"))
    if period is None or currency is None:
        return None
    low = _amount(match.group("a1"), match.group("k1"))
    high = low
    high_text = match.group("a2")
    if high_text is not None:
        high = _amount(high_text, match.group("k2"))
        second_currency = match.group("c2")
        if second_currency is not None and _CURRENCY_CODES.get(second_currency) != currency:
            return None
    if low <= 0 or high < low or high >= _MAX_AMOUNT:
        return None
    return SalaryFinding(
        minimum=low,
        maximum=high,
        currency=currency,
        period=period,
        evidence=match.group(0),
    )


def extract_salary(job: JobText) -> SalaryFinding | None:
    """Return a salary only when every explicit salary statement agrees."""
    if not job.description_text:
        return None
    findings: list[SalaryFinding] = []
    for match in _SALARY.finditer(job.description_text):
        finding = _to_finding(match)
        if finding is not None:
            findings.append(finding)
    if not findings:
        return None
    first = findings[0]
    key = (first.minimum, first.maximum, first.currency, first.period)
    if any((f.minimum, f.maximum, f.currency, f.period) != key for f in findings):
        return None
    return first
