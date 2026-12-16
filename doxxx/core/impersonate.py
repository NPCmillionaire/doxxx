import asyncio
import threading
from typing import Any, Callable, Literal, Optional

import httpx

try:
    from curl_cffi import requests as cffi
    from curl_cffi.requests.exceptions import RequestException as _CffiRequestException

    HAS_CURL_CFFI = True
    RequestException: tuple[type[Exception], ...] = (
        _CffiRequestException,
        httpx.HTTPError,
    )
except ImportError:  # pragma: no cover - optional dependency (e.g. Debian/Kali/Parrot)
    cffi = None  # type: ignore[assignment]
    HAS_CURL_CFFI = False
    RequestException = (httpx.HTTPError,)

from doxxx.core.helpers import get_global_timeout, get_proxy
from doxxx.core.result import Result

DEFAULT_IMPERSONATE = "chrome"
DEFAULT_TIMEOUT = 15.0

_FALLBACK_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class _HttpxSessionAdapter:
    """Drop-in subset of ``curl_cffi.requests.Session`` backed by ``httpx.Client``.

    Used automatically when ``curl_cffi`` is not installed (for example, in
    pure Debian/Kali/Parrot system packages where ``python3-curl-cffi`` is
    unavailable).
    """

    def __init__(
        self,
        *,
        impersonate: str = DEFAULT_IMPERSONATE,
        proxies: Optional[dict[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> None:
        self.impersonate = impersonate
        proxy = (proxies or {}).get("https") or (proxies or {}).get("http")
        client_kwargs: dict[str, Any] = {
            "headers": {"User-Agent": _FALLBACK_USER_AGENT},
            "http2": True,
        }
        if proxy:
            client_kwargs["proxy"] = proxy
        if timeout is not None:
            client_kwargs["timeout"] = timeout
        self._client = httpx.Client(**client_kwargs)

    @staticmethod
    def _translate_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
        translated = dict(kwargs)
        if "allow_redirects" in translated:
            translated["follow_redirects"] = translated.pop("allow_redirects")
        return translated

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        return self._client.request(method, url, **self._translate_kwargs(kwargs))

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self._client.get(url, **self._translate_kwargs(kwargs))

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self._client.post(url, **self._translate_kwargs(kwargs))

    def close(self) -> None:
        self._client.close()


_sessions: dict[tuple, Any] = {}
_key_locks: dict[tuple, threading.Lock] = {}
_warmed: set[tuple] = set()
_lock = threading.Lock()


def _enforce_global_timeout(session: Any) -> Any:
    """Make a session's requests honour -t even when the caller passes its own
    timeout (``get_warm_session().get(url, timeout=10)`` in a module)."""
    original = session.request

    def request(method: str, url: str, **kwargs: Any) -> Any:
        global_timeout = get_global_timeout()
        if global_timeout is not None:
            kwargs["timeout"] = global_timeout
        return original(method, url, **kwargs)

    session.request = request
    return session


def create_impersonate_session(
    impersonate: str = DEFAULT_IMPERSONATE,
    *,
    proxy: Optional[str] = None,
    timeout: Optional[float] = None,
) -> Any:
    """Create a standalone browser-impersonating session (or httpx fallback)."""
    proxies = {"http": proxy, "https": proxy} if proxy else None
    if cffi is not None:
        kwargs: dict[str, Any] = {
            # curl_cffi types this as a browser-name Literal; the value is a
            # validated runtime string, so widen it here only.
            "impersonate": impersonate,
            "proxies": proxies,
        }
        if timeout is not None:
            kwargs["timeout"] = timeout
        return _enforce_global_timeout(cffi.Session(**kwargs))  # type: ignore[arg-type]
    return _enforce_global_timeout(
        _HttpxSessionAdapter(
            impersonate=impersonate,
            proxies=proxies,
            timeout=timeout,
        )
    )


def impersonate_validate(
    url: str,
    func: Callable[[Any], Result],
    warmup_url: Optional[str] = None,
    impersonate: str = DEFAULT_IMPERSONATE,
    show_url: Optional[str] = None,
    **kwargs,
) -> Result:
    """Like ``generic_validate`` but routes the request through a browser-
    impersonating curl_cffi session (falling back to httpx if curl_cffi is not
    installed), so it clears TLS-fingerprint bot walls (e.g. DataDome) when
    ``curl_cffi`` is available.

    ``warmup_url`` is fetched once per session to obtain the clearance cookie the
    protected endpoint requires; a blocked warm-up still sets that cookie.
    """
    display_url = show_url or url
    try:
        response = impersonate_request(
            url, warmup_url=warmup_url, impersonate=impersonate, **kwargs
        )
        return func(response).update(url=display_url)
    except Exception as e:
        return Result.error(e, url=display_url)


def impersonate_request(
    url: str,
    method: Literal["GET", "POST"] = "GET",
    warmup_url: Optional[str] = None,
    impersonate: str = DEFAULT_IMPERSONATE,
    **kwargs,
) -> Any:
    """Issue a single request through a warmed, cookie-persistent browser-
    impersonating session and return the raw response. Reuses the same cached
    session as ``impersonate_validate`` for a given (impersonate, proxy), so a
    follow-up call (e.g. a profile API request) inherits the clearance cookie.
    """
    session = _get_warm_session(impersonate, get_proxy(), warmup_url)
    if get_global_timeout() is not None:
        kwargs["timeout"] = _timeout()
    else:
        kwargs.setdefault("timeout", _timeout())
    kwargs.setdefault("allow_redirects", False)
    return session.request(method, url, **kwargs)


def get_warm_session(
    impersonate: str = DEFAULT_IMPERSONATE,
    warmup_url: Optional[str] = None,
) -> Any:
    """Return the cached browser-impersonating session for the current proxy."""
    return _get_warm_session(impersonate, get_proxy(), warmup_url)


def get_impersonate_timeout() -> float:
    """Return the effective timeout for impersonated requests."""
    return _timeout()


async def impersonate_request_async(
    url: str,
    method: Literal["GET", "POST"] = "GET",
    warmup_url: Optional[str] = None,
    impersonate: str = DEFAULT_IMPERSONATE,
    **kwargs,
) -> Any:
    """``impersonate_request`` for the async email modules. curl_cffi's session
    API is blocking, so it runs in a worker thread; the session cache is shared
    with the synchronous username modules, so cookies carry over either way.
    """
    return await asyncio.to_thread(
        impersonate_request,
        url,
        method,
        warmup_url=warmup_url,
        impersonate=impersonate,
        **kwargs,
    )


def _get_warm_session(
    impersonate: str, proxy: Optional[str], warmup_url: Optional[str]
) -> Any:
    key = (impersonate, proxy)
    warmup_key = (*key, warmup_url)
    with _lock:
        session = _sessions.get(key)
        if session is None:
            session = create_impersonate_session(impersonate, proxy=proxy)
            _sessions[key] = session
            _key_locks[key] = threading.Lock()

        key_lock = _key_locks.get(key)
        if key_lock is None:
            key_lock = threading.Lock()
            _key_locks[key] = key_lock

    if warmup_url and warmup_key not in _warmed:
        with key_lock:
            if warmup_key not in _warmed:
                # A blocked (403) warm-up still returns normally and sets the cookie;
                # only a network error leaves the session unwarmed for a later retry.
                session.get(warmup_url, timeout=_timeout())
                _warmed.add(warmup_key)

    return session


def _timeout() -> float:
    # Honour the CLI -t flag (get_global_timeout), matching make_request();
    # fall back to DEFAULT_TIMEOUT when the user has not set one.
    global_timeout = get_global_timeout()
    return global_timeout if global_timeout is not None else DEFAULT_TIMEOUT
