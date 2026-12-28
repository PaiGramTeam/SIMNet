"""Daily reward component."""

import asyncio
from typing import Any

from httpx2 import QueryParams

from simnet.client.base import BaseClient
from simnet.client.routes import REWARD_URL
from simnet.errors import GeetestChallengeFailed, GeetestTriggered, NeedChallenge
from simnet.models.lab.daily import ClaimedDailyReward, DailyReward, DailyRewardInfo
from simnet.utils.enums import Game, Region
from simnet.utils.player import (
    recognize_genshin_server,
    recognize_planet_server,
    recognize_starrail_server,
    recognize_zzz_server,
)

__all__ = ("DailyRewardClient",)


def _check_verification(data: dict[str, Any], region: Region, *, submitted: bool) -> None:
    """Distinguish a new challenge from a rejected verification attempt."""
    if not isinstance(data, dict):
        raise TypeError("Invalid daily reward response")
    verification = data if region == Region.CHINESE else data.get("gt_result")
    if verification is None or (region == Region.CHINESE and "success" not in verification):
        return
    if not isinstance(verification, dict) or not isinstance(verification.get("success"), int):
        raise TypeError("Invalid daily reward verification response")
    if verification["success"] == 0:
        return
    if submitted:
        raise GeetestChallengeFailed
    gt, token = verification.get("gt"), verification.get("challenge")
    if not isinstance(gt, str) or not gt or not isinstance(token, str) or not token:
        raise NeedChallenge
    raise GeetestTriggered(gt, token)


class DailyRewardClient(BaseClient):
    """A client for interacting with the daily reward system."""

    async def request_daily_reward(
        self,
        endpoint: str,
        *,
        method: str = "GET",
        challenge: str | None = None,
        validate: str | None = None,
        game: Game | None = None,
        lang: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Makes a request to the daily reward endpoint.

        Args:
            endpoint (str): The endpoint to request.
            method (str): The HTTP method to use. Defaults to "GET".
            challenge (str): A challenge string for validating the request. Defaults to None.
            validate (str): A validation string for validating the request. Defaults to None.
            game (Game): The game to request data for. Defaults to None.
            lang (str): The language to use. Defaults to None.
            params (Dict[str, Any]): Any parameters to include in the request.

        Returns:
            A dictionary containing the response data.
        """
        headers: dict[str, str] = {}
        params = QueryParams(params)
        game = game or self.game

        base_url = REWARD_URL.get_url(self.region, game)
        params = params.merge(base_url.params)
        params = params.set("lang", lang or self.lang)

        if challenge is not None:
            headers["x-rpc-challenge"] = challenge
        if validate is not None:
            headers["x-rpc-validate"] = validate
            headers["x-rpc-seccode"] = f"{validate}|jordan"

        if game is Game.GENSHIN:
            headers["x-rpc-signgame"] = "hk4e"
        elif game is Game.ZZZ:
            headers["x-rpc-signgame"] = "zzz"
        elif game is Game.PLANET:
            headers["x-rpc-signgame"] = Game.PLANET.value

        if self.region == Region.OVERSEAS:
            headers["referer"] = "https://act.hoyolab.com/"
        elif self.region == Region.CHINESE:
            headers["x-rpc-device_name"] = "Chrome 20 2023"
            headers["x-rpc-channel"] = "chrome"
            headers["x-rpc-device_model"] = "Chrome 2023"
            headers["x-rpc-sys_version"] = "13"
            headers["x-rpc-platform"] = "android"
            if game == Game.GENSHIN:
                if endpoint in {"info", "home"}:
                    endpoint = f"hk4e/{endpoint}"
                headers["referer"] = (
                    "https://act.mihoyo.com/bbs/event/signin/hk4e/index.html?"
                    "bbs_auth_required=true&act_id=e202311201442471&"
                    "bbs_auth_required=true&bbs_presentation_style=fullscreen&"
                    "utm_source=bbs&utm_medium=mys&utm_campaign=icon"
                )
                params = params.set("uid", self.player_id)
                params = params.set("region", recognize_genshin_server(self.player_id))
            if game == Game.STARRAIL:
                headers["referer"] = (
                    "https://webstatic.mihoyo.com/bbs/event/signin/hkrpg/index.html?"
                    "bbs_auth_required=true&act_id=e202304121516551&"
                    "bbs_auth_required=true&bbs_presentation_style=fullscreen&"
                    "utm_source=bbs&utm_medium=mys&utm_campaign=icon"
                )
                params = params.set("uid", self.player_id)
                params = params.set("region", recognize_starrail_server(self.player_id))
            if game == Game.ZZZ:
                headers["referer"] = (
                    "https://act.mihoyo.com/bbs/event/signin/zzz/e202406242138391.html?"
                    "act_id=e202406242138391&mhy_auth_required=true&mhy_presentation_style=fullscreen&"
                    "utm_source=bbs&utm_medium=zzz&utm_campaign=icon"
                )
                params = params.set("uid", self.player_id)
                params = params.set("region", recognize_zzz_server(self.player_id))
            if game == Game.PLANET:
                headers["referer"] = (
                    "https://act.mihoyo.com/planet/community/signin/index.html?"
                    "bbs_auth_required=true&act_id=e202611241658231&"
                    "bbs_presentation_style=fullscreen&mhy_presentation_style=fullscreen&"
                    "utm_source=bbs&utm_medium=10&utm_campaign=icon"
                )
                params = params.set("uid", self.player_id)
                params = params.set("region", recognize_planet_server(self.player_id))

        url = base_url / endpoint

        return await self.request_lab(
            url,
            method,
            params=params,
            headers=headers,
            lang=lang,
        )

    async def get_reward_info(
        self,
        *,
        game: Game | None = None,
        lang: str | None = None,
    ) -> DailyRewardInfo:
        """Gets the daily reward info for the current user.

        Args:
            game (Game): The game to request data for. Defaults to None.
            lang (str): The language to use. Defaults to None.

        Returns:
            A DailyRewardInfo object containing information about the user's daily reward status.
        """
        data = await self.request_daily_reward("info", game=game, lang=lang)
        signed, days = data["is_sign"], data["total_sign_day"]
        if not isinstance(signed, int) or signed not in (0, 1):
            raise ValueError("Invalid daily sign-in status")
        if not isinstance(days, int) or isinstance(days, bool) or days < 0:
            raise ValueError("Invalid daily reward count")
        return DailyRewardInfo(bool(signed), days)

    async def get_monthly_rewards(
        self,
        *,
        game: Game | None = None,
        lang: str | None = None,
    ) -> list[DailyReward]:
        """Gets a list of all available rewards for the current month.

        Args:
            game (Game): The game to request data for. Defaults to None.
            lang (str): The language to use. Defaults to None.

        Returns:
            A list of DailyReward objects representing the available rewards for the current month.
        """
        data = await self.request_daily_reward(
            "home",
            game=game or self.game,
            lang=lang,
        )
        return [DailyReward(**i) for i in data["awards"]]

    async def _get_claimed_rewards_page(
        self,
        page: int,
        *,
        game: Game | None = None,
        lang: str | None = None,
    ) -> list[ClaimedDailyReward]:
        """Gets a single page of claimed rewards for the current user.

        Args:
            page (int): The page number to retrieve.
            game (Game): The game to request data for. Defaults to None.
            lang (str): The language to use. Defaults to None.

        Returns:
            A list of ClaimedDailyReward objects representing the claimed rewards for the current user on the specified
                page.
        """
        data = await self.request_daily_reward(
            "award", params={"current_page": page}, game=game or self.game, lang=lang
        )
        return [ClaimedDailyReward(**i) for i in data["list"]]

    async def claimed_rewards(
        self,
        *,
        limit: int | None = None,
        game: Game | None = None,
        lang: str | None = None,
    ) -> list[ClaimedDailyReward]:
        """Gets all claimed rewards for the current user.

        Args:
            limit (int): The maximum number of rewards to return. Defaults to None.
            game (Game): The game to request data for. Defaults to None.
            lang (str): The language to use. Defaults to None.

        Returns:
            A list of ClaimedDailyReward objects representing the claimed rewards for the current user.
        """
        result = []
        index = 0
        page = 1

        while True:
            if page >= 10:
                break

            fetched_items = await self._get_claimed_rewards_page(page, game=game or self.game, lang=lang)
            if not fetched_items:
                break

            # Calculate how many items should be added
            items_to_add = (
                limit - index if limit is not None and limit - index < len(fetched_items) else len(fetched_items)
            )

            result.extend(fetched_items[:items_to_add])
            index += items_to_add

            if limit is not None and index >= limit:
                break

            page += 1

        return result

    async def claim_daily_reward(
        self,
        *,
        challenge: str | None = None,
        validate: str | None = None,
        game: Game | None = None,
        lang: str | None = None,
        reward: bool = True,
    ) -> DailyReward | None:
        """
        Signs into lab and claims the daily reward.

        Args:
            challenge (str): A challenge string for validating the request. Defaults to None.
            validate (str): A validation string for validating the request. Defaults to None.
            game (Game): The game to claim the reward for. Defaults to None.
            lang (str): The language to use. Defaults to None.
            reward (bool): Whether to return the claimed reward. Defaults to True.

        Returns:
            If `reward` is True, a DailyReward object representing the claimed reward. Otherwise, None.
        """
        daily_reward = await self.request_daily_reward(
            "sign",
            method="POST",
            game=game or self.game,
            lang=lang,
            challenge=challenge,
            validate=validate,
        )

        _check_verification(daily_reward, self.region, submitted=bool(challenge and validate))

        if not reward:
            return None

        info, rewards = await asyncio.gather(
            self.get_reward_info(game=game or self.game, lang=lang),
            self.get_monthly_rewards(game=game or self.game, lang=lang),
        )
        if not info.signed_in or not 1 <= info.claimed_rewards <= len(rewards):
            return None
        return rewards[info.claimed_rewards - 1]
