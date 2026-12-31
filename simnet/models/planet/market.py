"""Petit Planet Starmigo Market responses."""

from enum import StrEnum
from typing import Annotated, TypeVar

from pydantic import AfterValidator, BeforeValidator

from simnet.models.base import APIModel

T = TypeVar("T")
# Repeated fields can be absent or null before the shop has refreshed.
_Rows = Annotated[tuple[T, ...], BeforeValidator(lambda value: () if value is None else value)]
_Name = Annotated[str, AfterValidator(lambda value: value.replace("{NON_BREAK_SPACE}", " ").strip())]


class PlanetGoodsKind(StrEnum):
    CLOTHING = "clothing"
    FURNITURE = "furniture"

    @property
    def category_id(self) -> int:
        return 5 if self is PlanetGoodsKind.CLOTHING else 4


class PlanetMarketItem(APIModel):
    item_id: int
    name: _Name = ""
    icon_url: str = ""
    category_l1: int = 0
    price: int | None = None


class PlanetCrop(PlanetMarketItem):
    price_multiplier: int | None = None


class PlanetMarketCountdown(APIModel):
    remain_seconds: int | None = None
    refresh_end_time: int | None = None


class PlanetVisitCode(APIModel):
    available: bool = False
    code: str = ""


class PlanetMarketPlayer(APIModel):
    uid: int | None = None
    avatar_url: str = ""


class PlanetMarketHome(APIModel):
    player: PlanetMarketPlayer | None = None
    crops: _Rows[PlanetCrop] = ()
    crop_price_from_muip: bool = False
    seeds: _Rows[PlanetMarketItem] = ()
    goods: _Rows[PlanetMarketItem] = ()
    crop_countdown: PlanetMarketCountdown | None = None
    seed_countdown: PlanetMarketCountdown | None = None
    goods_countdown: PlanetMarketCountdown | None = None
    timezone: int | None = None
    visit_code: PlanetVisitCode | None = None


class PlanetGoodsCategory(APIModel):
    id: int
    name: _Name = ""
    children: _Rows["PlanetGoodsCategory"] = ()


class PlanetGoodsCategories(APIModel):
    categories: _Rows[PlanetGoodsCategory] = ()


class PlanetMarketOption(APIModel):
    id: int
    value: _Name


class PlanetMarketOptions(APIModel):
    items: _Rows[PlanetMarketOption] = ()
    offset: int | None = None
    has_more: bool = False


class PlanetGoodsEntry(APIModel):
    item: PlanetMarketItem | None = None
    visit_code: str | None = None
    stale_period: bool = False
    publish_id: int | None = None
    batch_id: int | None = None


class PlanetGoodsList(APIModel):
    entries: _Rows[PlanetGoodsEntry] = ()
