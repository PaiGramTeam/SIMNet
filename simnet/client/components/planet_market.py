"""Read-only Starmigo Market queries for the selected Petit Planet role."""

from typing import Any

from simnet.client.base import BaseClient
from simnet.client.routes import PLANET_MARKET_URL
from simnet.models.planet.market import (
    PlanetGoodsCategories,
    PlanetGoodsKind,
    PlanetGoodsList,
    PlanetMarketHome,
    PlanetMarketOptions,
)
from simnet.utils.enums import Game, Region
from simnet.utils.player import recognize_planet_game_biz, recognize_planet_server, recognize_region

__all__ = ("PlanetMarketClient",)


class PlanetMarketClient(BaseClient):
    async def _request_planet_market(self, endpoint: str, lang: str | None, **filters: str | int) -> dict[str, Any]:
        uid = self.player_id
        if not uid or recognize_region(uid, Game.PLANET) != self.region:
            raise ValueError("A Petit Planet role in the selected region is required")
        language = lang or self.lang
        origin = "https://act.mihoyo.com/" if self.region == Region.CHINESE else "https://act.hoyoverse.com/"
        return await self.request_lab(
            PLANET_MARKET_URL.get_url(self.region) / endpoint,
            headers={"referer": origin},
            params={
                "game_biz": recognize_planet_game_biz(uid),
                "lang": language,
                "uid": uid,
                "region": recognize_planet_server(uid),
                **filters,
            },
            lang=language,
        )

    async def get_planet_market_home(self, *, lang: str | None = None) -> PlanetMarketHome:
        """Return the player's Greenmarket, seeds and Glenn's Goods for the current periods."""
        data = await self._request_planet_market("shop/home", lang)
        return PlanetMarketHome.model_validate(data)

    async def get_planet_goods_categories(self, *, lang: str | None = None) -> PlanetGoodsCategories:
        """Return the shop board's category tree."""
        data = await self._request_planet_market("goods/categories", lang)
        return PlanetGoodsCategories.model_validate(data)

    async def get_planet_market_options(
        self,
        kind: PlanetGoodsKind,
        keyword: str = "",
        *,
        category_l2: int = 0,
        offset: int = 0,
        limit: int = 100,
        lang: str | None = None,
    ) -> PlanetMarketOptions:
        """Look up item IDs by name within the clothing or furniture dictionary."""
        params: dict[str, str | int] = {"dict_type": kind.value, "offset": offset, "limit": limit}
        if category_l2:
            params["type"] = str(category_l2)
        if keyword:
            params["value"] = keyword
        data = await self._request_planet_market("market/filter_options", lang, **params)
        return PlanetMarketOptions.model_validate(data)

    async def get_planet_goods_list(
        self,
        kind: PlanetGoodsKind,
        item_id: int = 0,
        *,
        category_l2: int = 0,
        lang: str | None = None,
    ) -> PlanetGoodsList:
        """Fetch one batch of published shop listings, optionally filtered by item."""
        data = await self._request_planet_market(
            "goods/list", lang, category_l1=kind.category_id, category_l2=category_l2, filter_item_id=item_id
        )
        return PlanetGoodsList.model_validate(data)
