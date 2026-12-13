"""ORCID researcher registry lookup by public email.

Uses the official public ORCID v3.0 read-only search API. Passive — sends nothing.
"""

import contextlib

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://orcid.org"
API_BASE = "https://pub.orcid.org/v3.0"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


def _extract_person_extra(person: dict, extra: dict[str, str]) -> None:
    name_obj = person.get("name")
    if isinstance(name_obj, dict):
        credit = name_obj.get("credit-name")
        if isinstance(credit, dict) and credit.get("value"):
            extra["full_name"] = str(credit["value"]).strip()
        else:
            given = (name_obj.get("given-names") or {}).get("value") or ""
            family = (name_obj.get("family-name") or {}).get("value") or ""
            full = f"{given} {family}".strip()
            if full:
                extra["full_name"] = full

    bio_obj = person.get("biography")
    if isinstance(bio_obj, dict) and bio_obj.get("content"):
        extra["bio"] = str(bio_obj["content"]).strip()

    urls_obj = person.get("researcher-urls")
    if isinstance(urls_obj, dict):
        url_items = urls_obj.get("researcher-url") or []
        urls = [
            str(u["url"]["value"]).strip()
            for u in url_items
            if isinstance(u, dict) and isinstance(u.get("url"), dict) and u["url"].get("value")
        ]
        if urls:
            extra["websites"] = ", ".join(urls[:5])

    addr_obj = person.get("addresses")
    if isinstance(addr_obj, dict):
        addr_items = addr_obj.get("address") or []
        countries = [
            str(a["country"]["value"]).strip()
            for a in addr_items
            if isinstance(a, dict)
            and isinstance(a.get("country"), dict)
            and a["country"].get("value")
        ]
        if countries:
            extra["country"] = countries[0]


async def validate_orcid(email: str) -> Result:
    """Check whether an email address is published on a public ORCID researcher profile."""
    email_clean = email.strip()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(
                f"{API_BASE}/search/",
                params={"q": f'email:"{email_clean}"', "rows": 1},
                headers=HEADERS,
            )
            if response.status_code == 429:
                return Result.error("Rate limited", url=SHOW_URL)
            if response.status_code != 200:
                return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)

            try:
                data = response.json()
            except ValueError:
                return Result.error("Unexpected non-JSON response", url=SHOW_URL)

            if not isinstance(data, dict) or "num-found" not in data:
                return Result.error("Unexpected response format", url=SHOW_URL)

            if not data["num-found"]:
                return Result.available(url=SHOW_URL)

            results = data.get("result") or []
            if not results or not isinstance(results[0], dict):
                return Result.error("Unexpected empty ORCID result list", url=SHOW_URL)

            ident = results[0].get("orcid-identifier") or {}
            orcid_id = str(ident.get("path") or "").strip()
            if not orcid_id:
                return Result.error("Missing ORCID identifier in response", url=SHOW_URL)

            profile_url = str(ident.get("uri") or f"{SHOW_URL}/{orcid_id}")
            extra: dict[str, str] = {"orcid_id": orcid_id}

            with contextlib.suppress(httpx.HTTPError, ValueError):
                person_resp = await client.get(
                    f"{API_BASE}/{orcid_id}/person", headers=HEADERS
                )
                if person_resp.status_code == 200:
                    person_data = person_resp.json()
                    if isinstance(person_data, dict):
                        _extract_person_extra(person_data, extra)

            return Result.taken(url=profile_url, extra=extra)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except httpx.HTTPError as e:
        return Result.error(e, url=SHOW_URL)
