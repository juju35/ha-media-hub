"""Parental control: a title's minimum age, from its ratings (France's, else the United States', else any country's)."""

from __future__ import annotations

import re

# The ratings that are not a plain age, as the age they stand for.
_NAMED = {
    # United States, films and television
    "G": 0, "TV-Y": 0, "TV-G": 0, "TV-Y7": 7, "TV-Y7-FV": 7, "PG": 10, "TV-PG": 10,
    "PG-13": 13, "TV-14": 14, "R": 17, "TV-MA": 17, "NC-17": 18,
    # France, United Kingdom, Germany, elsewhere
    "U": 0, "TP": 0, "AL": 0, "TOUS PUBLICS": 0, "UC": 0, "0": 0, "A": 0,
    "12A": 12, "R18": 18, "X": 18, "E": 0, "L": 0, "ATP": 0, "APTA": 0,
}  # fmt: skip
# The ratings that stand for another age in one country (India: "A" is adults only).
_LOCAL = {("IN", "A"): 18, ("IN", "UA"): 12}
_NUMBER = re.compile(r"(\d{1,2})")


def age_of(rating: str | None, country: str | None = None) -> int | None:
    """The age a rating stands for (U → 0, PG-13 → 13, "-16" → 16, "FSK 12" → 12; India's A → 18), None when unknown."""
    text = str(rating or "").strip().upper()
    if not text:
        return None
    if (country, text) in _LOCAL:
        return _LOCAL[country, text]
    if text in _NAMED:
        return _NAMED[text]
    m = _NUMBER.search(text)
    if m and 0 <= int(m.group(1)) <= 21:
        return int(m.group(1))
    return None


def age_for(certifications: dict[str, str], region: str | None) -> int | None:
    """A title's minimum age: the rating of the home country first, then the United States', then the highest of the
    others (unknown: None)."""
    for country in (region, "US"):
        if country and (age := age_of(certifications.get(country), country)) is not None:
            return age
    ages = [a for a in (age_of(r, c) for c, r in certifications.items()) if a is not None]
    return max(ages) if ages else None


def allowed(age: int | None, adult: bool, limit: int | None) -> bool:
    """Whether a title may be shown to someone limited to `limit` (None: no limit). An adult title never is; a title
    with no known rating is."""
    if limit is None:
        return True
    if adult:
        return False
    return age is None or age <= limit
