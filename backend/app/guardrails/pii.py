"""PII (personally identifiable information) protection.

Sensitive numbers must never reach the LLM provider, our logs, or the database.
We detect them with patterns and replace them before anything else sees the text.
"""

import re

SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _passes_luhn(number: str) -> bool:
    """The checksum every real card number satisfies; filters out random digit runs."""
    digits = [int(d) for d in number if d.isdigit()][::-1]
    total = sum(
        d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(digits)
    )
    return total % 10 == 0


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Return the text with SSNs and card numbers replaced, plus what was found."""
    found: list[str] = []
    if SSN.search(text):
        found.append("ssn")
        text = SSN.sub("[REDACTED SSN]", text)

    def replace_card(match: re.Match) -> str:
        if _passes_luhn(match.group()):
            found.append("card_number")
            return "[REDACTED CARD]"
        return match.group()

    text = CARD.sub(replace_card, text)
    return text, found
