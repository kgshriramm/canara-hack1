import re
from urllib.parse import parse_qs, urlparse

from app.models.schemas import PayeeType

UPI_ID_REGEX = re.compile(r"^[a-zA-Z0-9.\-_]{2,}@[a-zA-Z0-9.\-_]{2,}$")


def is_valid_upi_id(value: str) -> bool:
    return bool(UPI_ID_REGEX.match(value.strip()))


def parse_upi_scan_payload(payload: str) -> dict[str, str]:
    value = payload.strip()
    if not value:
        return {}

    if value.lower().startswith("upi://"):
        parsed = urlparse(value)
        params = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}
        return params

    if "=" in value:
        return {k: v[0] for k, v in parse_qs(value).items() if v}

    return {"pa": value}


def classify_payee_type(
    upi_id: str,
    merchant_code: str | None,
    verified_merchant_upi_ids: set[str],
    known_personal_upi_ids: set[str],
) -> PayeeType:
    normalized_upi_id = upi_id.strip().lower()

    # Rule 1: explicit merchant code in UPI URI means merchant.
    if merchant_code:
        return "merchant"

    # Rule 2: known merchant registry check.
    if normalized_upi_id in verified_merchant_upi_ids:
        return "merchant"

    # Rule 3: known personal payee/contact list.
    if normalized_upi_id in known_personal_upi_ids:
        return "personal"

    # Rule 4: unknown if none of the above matched.
    return "unknown"
