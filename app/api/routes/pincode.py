import re
import time

import httpx
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/pincode", tags=["pincode"])

PIN_RE = re.compile(r"^\d{6}$")
INDIA_POST_URL = "https://api.postalpincode.in/pincode/{pin}"
CACHE_TTL_SECONDS = 60 * 60 * 24  # 24 hours
CACHE_MAX_SIZE = 2000

# Normalize India Post state names to match the frontend STATES dropdown list.
_STATE_ALIASES = {
    "nct of delhi": "Delhi",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "jammu and kashmir": "Jammu & Kashmir",
    "jammu & kashmir": "Jammu & Kashmir",
    "orissa": "Odisha",
    "uttaranchal": "Uttarakhand",
}

_cache: dict[str, tuple[float, dict]] = {}


class PincodeOut(BaseModel):
    pin: str
    city: str
    district: str
    state: str


def _normalize_state(raw: str) -> str:
    cleaned = (raw or "").strip()
    return _STATE_ALIASES.get(cleaned.lower(), cleaned)


def _pick_city(post_offices: list[dict], district: str) -> str:
    for field in ("Block", "Division", "Name"):
        for po in post_offices:
            val = (po.get(field) or "").strip()
            if val and val.upper() not in {"NA", "N/A", "NOT AVAILABLE"}:
                return val
    return district


@router.get("/{pin}", response_model=PincodeOut)
def lookup_pincode(pin: str):
    cleaned_pin = pin.strip()
    if not PIN_RE.match(cleaned_pin):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="PIN code must be 6 digits",
        )

    now = time.monotonic()
    cached = _cache.get(cleaned_pin)
    if cached and cached[0] > now:
        return PincodeOut(**cached[1])

    try:
        with httpx.Client(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            resp = client.get(INDIA_POST_URL.format(pin=cleaned_pin))
            resp.raise_for_status()
            payload = resp.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="PIN code lookup service is temporarily unavailable",
        ) from None

    if not isinstance(payload, list) or not payload:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unexpected response from PIN code lookup service",
        )

    entry = payload[0]
    post_offices = entry.get("PostOffice") or []
    if entry.get("Status") != "Success" or not post_offices:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PIN code not found",
        )

    first = post_offices[0]
    district = (first.get("District") or "").strip()
    state = _normalize_state(first.get("State") or "")
    city = _pick_city(post_offices, district)

    result = {"pin": cleaned_pin, "city": city, "district": district, "state": state}
    if len(_cache) >= CACHE_MAX_SIZE:
        _cache.clear()
    _cache[cleaned_pin] = (now + CACHE_TTL_SECONDS, result)
    return PincodeOut(**result)
