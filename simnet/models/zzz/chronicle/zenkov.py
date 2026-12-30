"""Enigma of the Labyrinth summaries and recent extractions."""

import builtins
from typing import Any

from simnet.models.base import APIModel, Field, TimeDeltaField
from simnet.models.starrail.chronicle.base import PartialTime
from simnet.models.zzz.chronicle.abyss_abstract import ZZZAbyssDuty
from simnet.models.zzz.chronicle.challenge import ZZZChallengeCharacter


class ZZZZenkovQuest(APIModel):
    cur_quest: int
    max_quest: int


class ZZZZenkovCoin(APIModel):
    cur_coin: int
    max_coin: int


class ZZZZenkovSeason(APIModel):
    cur_season_id: int
    season_level: int
    season_stage: int | None = None
    season_quest: ZZZZenkovQuest | None = None
    season_coin: ZZZZenkovCoin | None = None
    refresh_time: TimeDeltaField | None = None


class ZZZZenkovMedal(APIModel):
    medal_id: int
    name: str
    medal_icon: str = ""
    unlock: bool


class ZZZZenkovGoods(APIModel):
    goods_id: int
    name: str
    goods_icon: str = ""
    unlock: bool
    number: int | None = None


class ZZZZenkovCollectionProgress(APIModel):
    cur: int
    total: int


class ZZZZenkovMedals(ZZZZenkovCollectionProgress):
    list: builtins.list[ZZZZenkovMedal] = Field(default_factory=list)


class ZZZZenkovGoodsList(ZZZZenkovCollectionProgress):
    list: builtins.list[ZZZZenkovGoods] = Field(default_factory=list)


class ZZZZenkovCollection(APIModel):
    medal_data: ZZZZenkovMedals | None = None
    goods_data: ZZZZenkovGoodsList | None = None


class ZZZZenkovMining(APIModel):
    unlock: bool
    pipeline_list: list[dict[str, Any]] = Field(default_factory=list)


class ZZZZenkovRank(APIModel):
    """Percentage ranks use hundredths of a percentage point."""

    max_rank: int | None = None
    is_show_percent: bool | None = None


class ZZZZenkovMap(ZZZZenkovRank):
    map_id: int
    map_name: str
    hard_unlock: bool
    hell_unlock: bool
    is_challenge: bool
    leave_percent: int | None = None
    max_price: str | None = None


class ZZZZenkovAbstractInfo(ZZZZenkovRank):
    """Account-wide totals, progression and high-risk map statistics."""

    nick_name: str = ""
    avatar_icon: str = ""
    collect_total_value: str | None = None
    big_red_num: str | None = None
    millions_evacuations: str | None = None
    refresh_time: TimeDeltaField | None = None
    abyss_unlock: bool
    abyss_duty: ZZZAbyssDuty | None = None
    season_unlock: bool = False
    season_data: ZZZZenkovSeason | None = None
    map_list: list[ZZZZenkovMap] = Field(default_factory=list)
    collection_data: ZZZZenkovCollection | None = None
    mining_data: ZZZZenkovMining | None = None


class ZZZZenkovItem(APIModel):
    id: int
    name: str
    icon_url: str = ""
    price: str | None = None
    is_gt_million: bool = False
    rarity: int


class ZZZZenkovRecord(APIModel):
    """The challenge time is elapsed time and may have a zero calendar date."""

    map_id: int
    map_name: str
    difficult: str
    start_time: PartialTime | None = None
    challenge_time: PartialTime | None = None
    is_success: bool
    avatar_list: list[ZZZChallengeCharacter] = Field(default_factory=list)
    item_list: list[ZZZZenkovItem] = Field(default_factory=list)
    material_total_value: str | None = None


class ZZZZenkovDetail(ZZZZenkovRank):
    """Most recent challenges matching the requested map and difficulty."""

    map_list: list[ZZZZenkovMap] = Field(default_factory=list)
    record_list: list[ZZZZenkovRecord]
