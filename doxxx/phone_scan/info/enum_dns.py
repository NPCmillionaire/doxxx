"""RFC 6116 ENUM DNS (e164.arpa) NAPTR lookup via DNS-over-HTTPS.

Resolves public ENUM NAPTR records for any E.164 phone number to surface
published SIP, email, web, or tel pointers. Passive DNS query — sends nothing
to the phone number.
"""

import re

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SITE_NAME = "ENUM DNS"

DOH_URL = "https://cloudflare-dns.com/dns-query"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/dns-json"}

# NAPTR rdata format: order pref "flags" "service" "regexp" replacement
_NAPTR_RE = re.compile(
    r'^\d+\s+\d+\s+"[^"]*"\s+"([^"]*)"\s+"([^"]*)"\s+\S+$'
)


def _extract_uri(regexp_field: str) -> str:
    """Extract the replacement URI from a standard ENUM NAPTR regex (!^.*$!uri!)."""
    if len(regexp_field) < 3:
        return ""
    delim = regexp_field[0]
    parts = regexp_field.split(delim)
    if len(parts) >= 3 and parts[2]:
        return parts[2].strip()
    return ""


async def validate_enum_dns(phone: str) -> Result:
    """Query public ENUM DNS (e164.arpa) NAPTR records for a phone number."""
    normalized = normalize_phone(phone)
    if not normalized:
        return Result.error(f"Invalid phone number: {phone}")

    digits = normalized.lstrip("+")
    fqdn = ".".join(reversed(digits)) + ".e164.arpa"
    show_url = f"https://dns.google/query?name={fqdn}&rr_type=NAPTR"
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(
                DOH_URL,
                params={"name": fqdn, "type": "NAPTR"},
                headers=HEADERS,
            )
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=show_url)
    except httpx.HTTPError as e:
        return Result.error(e, url=show_url)

    if response.status_code == 429:
        return Result.error("Rate limited", url=show_url)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=show_url)

    try:
        data = response.json()
    except ValueError:
        return Result.error("Unexpected non-JSON DoH response", url=show_url)

    if not isinstance(data, dict) or "Status" not in data:
        return Result.error("Unexpected DoH response format", url=show_url)

    dns_status = data.get("Status")
    if dns_status == 3:
        # NXDOMAIN: explicitly not registered in e164.arpa
        return Result.available(url=show_url)
    if dns_status != 0:
        return Result.error(f"DNS lookup returned RCODE {dns_status}", url=show_url)

    answers = data.get("Answer")
    if not answers:
        return Result.available(url=show_url)

    naptr_uris: list[str] = []
    services: list[str] = []
    extra: dict[str, str | int] = {"enum_domain": fqdn}

    for ans in answers:
        if not isinstance(ans, dict) or ans.get("type") != 35:
            continue
        rdata = str(ans.get("data") or "").strip()
        match = _NAPTR_RE.match(rdata)
        if not match:
            continue
        service, regexp_field = match.group(1), match.group(2)
        uri = _extract_uri(regexp_field)
        if service and service not in services:
            services.append(service)
        if uri and uri not in naptr_uris:
            naptr_uris.append(uri)
            low = uri.lower()
            if low.startswith("sip:") and "sip" not in extra:
                extra["sip"] = uri
            elif low.startswith("mailto:") and "email" not in extra:
                extra["email"] = uri.removeprefix("mailto:")
            elif low.startswith(("http://", "https://")) and "website" not in extra:
                extra["website"] = uri

    if not naptr_uris and not services:
        return Result.available(url=show_url)

    extra["record_count"] = len(naptr_uris) or len(services)
    if services:
        extra["services"] = ", ".join(services[:5])
    if naptr_uris:
        extra["pointers"] = ", ".join(naptr_uris[:5])
    return Result.taken(url=show_url, extra=extra)
