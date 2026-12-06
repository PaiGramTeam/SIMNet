import asyncio
from collections.abc import Mapping
from typing import Any

from simnet.client.components.chronicle.base import BaseChronicleClient
from simnet.models.lab.record import RecordCard
from simnet.models.planet.chronicle.stats import PlanetUserInfo, PlanetUserStats
from simnet.utils.enums import Game
from simnet.utils.player import recognize_planet_server, recognize_region

__all__ = ("PlanetBattleChronicleClient",)


class PlanetBattleChronicleClient(BaseChronicleClient):
    """A client for retrieving data from Planet's battle chronicle component.

    This class is used to retrieve various data objects from Planet's battle chronicle component,
    including real-time notes, user statistics, and character information.
    """

    async def _request_planet_record(
        self,
        endpoint: str,
        player_id: int | None = None,
        endpoint_type: str = "api",
        method: str = "GET",
        lang: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        """Get an arbitrary object from Planet's battle chronicle.

        Args:
            endpoint (str): The endpoint of the object to retrieve.
            player_id (Optional[int], optional): The player ID. Defaults to None.
            method (str, optional): The HTTP method to use. Defaults to "GET".
            lang (Optional[str], optional): The language of the data. Defaults to None.
            payload (Optional[Dict[str, Any]], optional): The request payload. Defaults to None.

        Returns:
            Mapping[str, Any]: The requested object.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        payload = dict(payload or {})

        player_id = player_id or self.player_id
        payload = dict(
            role_id=player_id,
            uid=player_id,
            server=recognize_planet_server(player_id),
            region=recognize_planet_server(player_id),
            **payload,
        )

        data, params = None, None
        if method == "POST":
            data = payload
        else:
            params = payload

        return await self.request_game_record(
            endpoint,
            endpoint_type=endpoint_type,
            lang=lang,
            game=Game.PLANET,
            region=recognize_region(player_id, game=Game.PLANET),
            params=params,
            data=data,
        )

    async def get_planet_user(
        self,
        player_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> "PlanetUserStats":
        """Get Planet user statistics.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            PlanetUserStats: The requested user statistics.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        index_data, basic_info = await asyncio.gather(
            self._request_planet_record("index", player_id, lang=lang),
            self._request_planet_record("role/basicInfo", player_id, lang=lang),
        )
        basic_data = PlanetUserInfo(**basic_info)
        return PlanetUserStats(**index_data, info=basic_data)

    async def get_record_card(
        self,
        account_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> RecordCard | None:
        """Get a planet player record cards.

        Args:
            account_id: Optional[int], the user's account ID, defaults to None
            lang: Optional[str], the language version of the request, defaults to None

        Returns:
            Planet user record cards.

        Returns:
            Optional[RecordCard]: RecordCard objects.
        """
        account_id = account_id or self.account_id

        record_cards = await self.get_record_cards(account_id, lang=lang)

        for record_card in record_cards:
            if record_card.game == Game.PLANET:
                return record_card

        return None
