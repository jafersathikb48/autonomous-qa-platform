import re


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_price(text: str) -> float:
    match = re.fullmatch(r"\$(\d+(?:\.\d{1,2})?)", text.strip())
    if not match:
        raise ValueError(f"not a price: {text!r}")
    return float(match.group(1))
