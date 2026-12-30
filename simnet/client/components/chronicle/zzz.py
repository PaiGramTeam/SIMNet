import asyncio
from collections.abc import Mapping
from typing import Any

from simnet.client.components.chronicle.base import BaseChronicleClient
from simnet.errors import BadRequest, DataNotPublic, InvalidCookies
from simnet.models.lab.record import RecordCard
from simnet.models.zzz.calculator import ZZZCalculatorCharacterDetails
from simnet.models.zzz.chronicle.abyss_abstract import ZZZAbyssAbstract
from simnet.models.zzz.chronicle.abysss2_abstract import ZZZAbysss2Abstract
from simnet.models.zzz.chronicle.challenge import ZZZChallenge
from simnet.models.zzz.chronicle.challenge_mem import ZZZChallengeMem
from simnet.models.zzz.chronicle.gacha_detail import ZZZGachaDetail
from simnet.models.zzz.chronicle.hadal import ZZZHadalInfo
from simnet.models.zzz.chronicle.holo_boss_detail import ZZZHoloBossDetail
from simnet.models.zzz.chronicle.notes import ZZZNote
from simnet.models.zzz.chronicle.stats import (
    ZZZAvatarBasic,
    ZZZBuddyBasic,
    ZZZUserStats,
)
from simnet.models.zzz.chronicle.zenkov import ZZZZenkovAbstractInfo, ZZZZenkovDetail
from simnet.utils.enums import Game
from simnet.utils.player import recognize_region, recognize_zzz_server

__all__ = ("ZZZBattleChronicleClient",)


class ZZZBattleChronicleClient(BaseChronicleClient):
    """A client for retrieving data from ZZZ's battle chronicle component.

    This class is used to retrieve various data objects from StarRail's battle chronicle component,
    including real-time notes, user statistics, and character information.
    """

    async def _request_zzz_record(
        self,
        endpoint: str,
        player_id: int | None = None,
        endpoint_type: str = "api",
        method: str = "GET",
        lang: str | None = None,
        payload: dict[str, Any] | None = None,
        *,
        uid_only: bool = False,
    ) -> Mapping[str, Any]:
        """Get an arbitrary object from ZZZ's battle chronicle.

        Args:
            endpoint (str): The endpoint of the object to retrieve.
            player_id (Optional[int], optional): The player ID. Defaults to None.
            method (str, optional): The HTTP method to use. Defaults to "GET".
            lang (Optional[str], optional): The language of the data. Defaults to None.
            payload (Optional[Dict[str, Any]], optional): The request payload. Defaults to None.
            uid_only: Omit the legacy role_id and server aliases.

        Returns:
            Mapping[str, Any]: The requested object.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        player_id = player_id or self.player_id
        server = recognize_zzz_server(player_id)
        if uid_only:
            payload = dict(uid=player_id, region=server, **(payload or {}))
        else:
            payload = dict(role_id=player_id, uid=player_id, server=server, region=server, **(payload or {}))

        data, params = None, None
        if method == "POST":
            data = payload
        else:
            params = payload

        return await self.request_game_record(
            endpoint,
            endpoint_type=endpoint_type,
            lang=lang,
            game=Game.ZZZ,
            region=recognize_region(player_id, game=Game.ZZZ),
            params=params,
            data=data,
        )

    async def get_zzz_notes(
        self,
        player_id: int | None = None,
        lang: str | None = None,
        autoauth: bool = True,
    ) -> ZZZNote:
        """Get ZZZ's real-time notes.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.
            autoauth (bool, optional): Whether to automatically authenticate the user. Defaults to True.

        Returns:
            ZZZNote: The requested real-time notes.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        try:
            data = await self._request_zzz_record("note", player_id, lang=lang)
        except DataNotPublic as e:
            # error raised only when real-time notes are not enabled
            if player_id and self.player_id != player_id:
                raise BadRequest(e.response, "Cannot view real-time notes of other users.") from e
            if not autoauth:
                raise BadRequest(e.response, "Real-time notes are not enabled.") from e
            await self.update_settings(3, True, game=Game.ZZZ)
            data = await self._request_zzz_record("note", player_id, lang=lang)

        return ZZZNote(**data)

    async def get_zzz_notes_by_stoken(
        self,
        lang: str | None = None,
    ) -> ZZZNote:
        """Get zzz's real-time notes.

        Args:
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZNote (ZZZNote): The requested real-time notes.

        Raises:
            BadRequest: If the request is invalid.
        """
        stoken = self.cookies.get("stoken")
        if stoken is None:
            raise InvalidCookies(message="stoken not found in cookies.")
        stuid = self.cookies.get("stuid")
        if stuid is None and self.account_id is None:
            raise InvalidCookies(message="account_id or stuid not found")
        if self.account_id is not None and stuid is None:
            self.cookies.set("stuid", str(self.account_id))
        data = await self._request_zzz_record("widget", lang=lang)
        return ZZZNote(**data)

    async def get_zzz_user(
        self,
        player_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> "ZZZUserStats":
        """Get ZZZ user statistics.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZUserStats: The requested user statistics.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        data = await self._request_zzz_record("index", player_id, lang=lang)
        return ZZZUserStats(**data)

    async def get_zzz_abyss_abstract(
        self,
        player_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> "ZZZAbyssAbstract":
        """Get ZZZ abyss abstract statistics.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZAbyssAbstract: The requested abyss abstract statistics.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        data = await self._request_zzz_record("abyss_abstract", player_id, lang=lang)
        return ZZZAbyssAbstract(**data)

    async def get_zzz_abysss2_abstract(
        self,
        player_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> "ZZZAbysss2Abstract":
        """Get ZZZ abysss2 abstract statistics.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZAbyssAbstract: The requested abyss abstract statistics.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        data = await self._request_zzz_record("abysss2_abstract", player_id, lang=lang)
        return ZZZAbysss2Abstract(**data)

    async def get_zzz_characters(
        self,
        player_id: int | None = None,
        lang: str | None = None,
    ) -> "ZZZAvatarBasic":
        """Get ZZZ character basic information.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZAvatarBasic: The requested character information.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        data = await self._request_zzz_record("avatar/basic", player_id, lang=lang)
        return ZZZAvatarBasic(**data)

    async def get_zzz_character_info(
        self,
        characters: list[int],
        player_id: int | None = None,
        lang: str | None = None,
    ) -> "ZZZCalculatorCharacterDetails":
        """Get ZZZ character detail information.

        Args:
            characters (List[int]): A list of character IDs.
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZCalculatorCharacterDetails: The requested character information.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """

        def _get_payload(cid: int) -> dict:
            """
            Creates a payload dictionary for a given character ID.

            Args:
                cid (int): The character ID.

            Returns:
                dict: A dictionary containing the payload with the character ID.
            """
            return {"need_wiki": "true", "id_list[]": cid}

        ch = characters
        if isinstance(characters, int):
            ch = [characters]

        chunk_size = 5
        results: list[Mapping[str, Any]] = []
        for i in range(0, len(ch), chunk_size):
            chunk = ch[i : i + chunk_size]
            tasks = [
                self._request_zzz_record("avatar/info", player_id, lang=lang, payload=_get_payload(cid))
                for cid in chunk
            ]
            batch_results = await asyncio.gather(*tasks)
            results.extend(batch_results)

        data = [data["avatar_list"][0] for data in results]
        return ZZZCalculatorCharacterDetails(avatar_list=data)

    async def get_zzz_buddy_list(
        self,
        player_id: int | None = None,
        lang: str | None = None,
    ) -> "ZZZBuddyBasic":
        """Get ZZZ buddy basic information.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZBuddyBasic: The requested buddy information.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        data = await self._request_zzz_record("buddy/info", player_id, lang=lang)
        return ZZZBuddyBasic(**data)

    async def get_zzz_challenge(
        self,
        player_id: int | None = None,
        previous: bool = False,
        lang: str | None = None,
    ) -> ZZZChallenge:
        """Get zzz challenge runs.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            previous (bool, optional): Whether to get previous runs. Defaults to False.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZChallenge: The requested challenge runs.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        payload = {"schedule_type": 2 if previous else 1, "need_all": "true"}
        data = await self._request_zzz_record("challenge", player_id, lang=lang, payload=payload)
        return ZZZChallenge(**data)

    async def get_zzz_hadal_info_v2(
        self,
        player_id: int | None = None,
        previous: bool = False,
        lang: str | None = None,
    ) -> ZZZHadalInfo:
        """Retrieve Hadal information for a ZZZ player.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            previous (bool, optional): Whether to retrieve previous Hadal information. Defaults to False.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZHadalInfo: The requested Hadal information.

        Raises:
            BadRequest: If the request parameters are invalid or the request fails.
            DataNotPublic: If the requested data is not publicly available.
        """
        payload = {"schedule_type": 2 if previous else 1, "need_all": "true"}
        data = await self._request_zzz_record("hadal_info_v2", player_id, lang=lang, payload=payload)
        return ZZZHadalInfo(**data)

    async def get_zzz_challenge_mem(
        self,
        player_id: int | None = None,
        previous: bool = False,
        lang: str | None = None,
    ) -> ZZZChallengeMem:
        """Get zzz challenge mem runs.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            previous (bool, optional): Whether to get previous runs. Defaults to False.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZChallengeMem: The requested challenge mem runs.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        payload = {"schedule_type": 2 if previous else 1}
        data = await self._request_zzz_record("hadal_mem_detail_v2", player_id, lang=lang, payload=payload)
        return ZZZChallengeMem(**data)

    async def get_zzz_challenge_holo(
        self,
        player_id: int | None = None,
        previous: bool = False,
        lang: str | None = None,
    ) -> ZZZHoloBossDetail:
        """Get zzz challenge holo runs.

        Args:
            player_id (Optional[int], optional): The player ID. Defaults to None.
            previous (bool, optional): Whether to get previous runs. Defaults to False.
            lang (Optional[str], optional): The language of the data. Defaults to None.

        Returns:
            ZZZHoloBossDetail: The requested challenge holo runs.

        Raises:
            BadRequest: If the request is invalid.
            DataNotPublic: If the requested data is not public.
        """
        payload = {"schedule_type": 2 if previous else 1}
        data = await self._request_zzz_record("holo_boss_detail", player_id, lang=lang, payload=payload)
        return ZZZHoloBossDetail(**data)

    async def get_zzz_zenkov_abstract_info(
        self, player_id: int | None = None, lang: str | None = None
    ) -> ZZZZenkovAbstractInfo:
        """Get Enigma of the Labyrinth progression, map stats and collections."""
        data = await self._request_zzz_record("zenkov_abstract_info", player_id, lang=lang, uid_only=True)
        return ZZZZenkovAbstractInfo(**data)

    async def get_zzz_zenkov_detail(
        self,
        player_id: int | None = None,
        *,
        map_id: int | None = None,
        difficulty: int | None = None,
        lang: str | None = None,
    ) -> ZZZZenkovDetail:
        """Get the last eight matching runs. Difficulty 1 is Hard and 2 is Hell."""
        filters = {}
        if map_id is not None:
            if map_id <= 0:
                raise ValueError("Map ID must be positive")
            filters["map_ids[]"] = map_id
        if difficulty is not None:
            if difficulty not in (1, 2):
                raise ValueError("Invalid labyrinth difficulty")
            filters["difficulty"] = difficulty
        data = await self._request_zzz_record("zenkov_detail", player_id, lang=lang, payload=filters, uid_only=True)
        return ZZZZenkovDetail(**data)

    async def get_zzz_cur_gacha_detail(
        self,
        player_id: int | None = None,
        lang: str | None = None,
    ) -> ZZZGachaDetail:
        """
        Retrieve the current gacha detail for a ZZZ player.

        Args:
            player_id (Optional[int]): The target player's ID. If None, the client's default player ID is used.
            lang (Optional[str]): Optional language code for localized data (e.g. "en", "zh-CN").

        Returns:
            ZZZGachaDetail: Parsed detail object for the current gacha pool.

        Raises:
            BadRequest: If the request parameters are invalid or the request fails.
            DataNotPublic: If the requested data is not publicly available.
        """
        data = await self._request_zzz_record("cur_gacha_detail", player_id, lang=lang)
        return ZZZGachaDetail(**data)

    async def get_wish_page_by_hoyolab(
        self,
        end_id: int,
        banner_type: str,
        player_id: int | None = None,
        lang: str | None = None,
    ) -> Mapping[str, Any]:
        return await self._request_zzz_record(
            "gacha_record",
            player_id,
            lang=lang,
            payload={
                "gacha_type": banner_type,
                "end_id": end_id,
            },
        )

    async def get_record_card(
        self,
        account_id: int | None = None,
        *,
        lang: str | None = None,
    ) -> RecordCard | None:
        """Get a zzz player record cards.

        Args:
            account_id: Optional[int], the user's account ID, defaults to None
            lang: Optional[str], the language version of the request, defaults to None

        Returns:
            Starrail user record cards.

        Returns:
            Optional[RecordCard]: RecordCard objects.
        """
        account_id = account_id or self.account_id

        record_cards = await self.get_record_cards(account_id, lang=lang)

        for record_card in record_cards:
            if record_card.game == Game.ZZZ:
                return record_card

        return None
