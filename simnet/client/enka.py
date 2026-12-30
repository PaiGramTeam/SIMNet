"""Credential-free access to public Enka.Network showcases."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Self, TypeVar

import httpx2
from pydantic import ValidationError

from simnet.errors import (
    EnkaError,
    EnkaInvalidResponse,
    EnkaInvalidUID,
    EnkaMaintenance,
    EnkaPlayerNotFound,
    EnkaProfileUnavailable,
    EnkaRateLimited,
    EnkaUnavailable,
    EnkaUpstreamBusy,
    EnkaUpstreamError,
    EnkaUpstreamTimeout,
    NetworkError,
    TimedOut,
)
from simnet.models.enka.genshin.showcase import GenshinShowcase
from simnet.models.enka.genshin.showcase import parse_uid as genshin_uid
from simnet.models.enka.starrail.showcase import StarRailShowcase
from simnet.models.enka.starrail.showcase import parse_uid as starrail_uid
from simnet.models.enka.zzz.showcase import ZZZShowcase
from simnet.models.enka.zzz.showcase import parse_uid as zzz_uid

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import TracebackType

    from simnet.utils.types import TimeoutTypes

__all__ = ("EnkaClient",)

_Showcase = TypeVar("_Showcase", GenshinShowcase, StarRailShowcase, ZZZShowcase)
_LOGGER = logging.getLogger(__name__)
_DEFAULT_AGENT = "SIMNet (+https://github.com/PaiGramTeam/SIMNet)"
_STATUS_ERRORS = {
    424: EnkaMaintenance,
    429: EnkaRateLimited,
    500: EnkaUpstreamError,
    503: EnkaUnavailable,
    504: EnkaUpstreamTimeout,
}
_CODE_ERRORS = {
    (400, "wrong_uid"): EnkaInvalidUID,
    (404, "not_found"): EnkaPlayerNotFound,
    (404, "profile_unavailable"): EnkaProfileUnavailable,
    (429, "upstream_busy"): EnkaUpstreamBusy,
}


def _response_error(response: httpx2.Response) -> EnkaError:
    status = response.status_code
    error = _STATUS_ERRORS.get(status, EnkaError)
    if status in {400, 404, 429}:
        try:
            body = response.json()
        except ValueError:
            # Rate limiting can happen before the request reaches the JSON endpoint.
            return error(status)
        if isinstance(body, dict) and isinstance(code := body.get("code"), str):
            error = _CODE_ERRORS.get((status, code), error)
    return error(status)


class EnkaClient:
    """An independent HTTP session for public UID lookups, with no account credentials."""

    def __init__(
        self,
        *,
        user_agent: str = _DEFAULT_AGENT,
        timeout: TimeoutTypes = 12.0,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        if not user_agent.strip() or not user_agent.isascii() or not user_agent.isprintable():
            raise ValueError("Expected a non-empty printable ASCII User-Agent")
        self._user_agent = user_agent.strip()
        self._http = httpx2.AsyncClient(timeout=timeout, transport=transport)

    async def __aenter__(self) -> Self:
        await self._http.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self._http.__aexit__(exc_type, exc_val, exc_tb)

    async def shutdown(self) -> None:
        """Close the session when used outside an async context manager."""
        await self._http.aclose()

    async def get_genshin_showcase(self, uid: int | str) -> GenshinShowcase:
        """Fetch one Genshin showcase. Cache it for the returned ttl before requesting it again.

        An empty character list is a valid response. Enka errors raise EnkaError
        subclasses, while connection failures and timeouts raise NetworkError.
        """
        return await self._fetch(uid, genshin_uid, "/api/uid/{}/", GenshinShowcase)

    async def get_starrail_showcase(self, uid: int | str) -> StarRailShowcase:
        """Fetch one public Star Rail showcase, including support builds. Observe the returned ttl."""
        return await self._fetch(uid, starrail_uid, "/api/hsr/uid/{}", StarRailShowcase)

    async def get_zzz_showcase(self, uid: int | str) -> ZZZShowcase:
        """Fetch a Zenless Zone Zero showcase without account credentials. Observe the returned ttl."""
        return await self._fetch(uid, zzz_uid, "/api/zzz/uid/{}", ZZZShowcase)

    async def _fetch(
        self, uid: int | str, parse_uid: Callable[[object], int], path: str, model: type[_Showcase]
    ) -> _Showcase:
        try:
            player_id = parse_uid(uid)
        except ValueError as exc:
            raise EnkaInvalidUID from exc

        # Send a standalone request so even cookies set by a previous response are omitted.
        request = httpx2.Request(
            "GET",
            "https://enka.network" + path.format(player_id),
            headers={"User-Agent": self._user_agent, "Accept": "application/json"},
        )
        _LOGGER.debug("Fetching public showcase (%s)", model.__name__)
        try:
            response = await self._http.send(request)
        except httpx2.TimeoutException as exc:
            _LOGGER.warning("Enka showcase request timed out")
            raise TimedOut("Enka showcase request timed out") from exc
        except httpx2.HTTPError as exc:
            _LOGGER.warning("Enka showcase connection failed (%s)", type(exc).__name__)
            raise NetworkError("Enka showcase connection failed") from exc

        if response.status_code != 200:
            error = _response_error(response)
            _LOGGER.warning("Enka showcase request failed (%s, HTTP %d)", error.code, response.status_code)
            raise error

        try:
            result = model.model_validate_json(response.content)
        except ValidationError as exc:
            _LOGGER.warning("Invalid Enka showcase response")
            raise EnkaInvalidResponse(response.status_code) from exc
        if result.uid != player_id:
            _LOGGER.warning("Enka showcase UID mismatch")
            raise EnkaInvalidResponse(response.status_code)
        return result
