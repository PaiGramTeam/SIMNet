"""Petit Planet battle chronicle models."""

import typing

from simnet.models.base import APIModel, DateTimeField


class PlanetUserInfo(APIModel):
    """Petit Planet player profile."""

    nickname: str
    region: str
    level: int
    avatar: str
    avatar_id: int
    galaxy_type: int
    galaxy_name: str
    main_land_name: str
    cumulative_login_days: int
    planet_tree_level: int
    is_online: bool
    register_time: DateTimeField
    last_login_time: DateTimeField


class PlanetNpcInfo(APIModel):
    """Petit Planet npc info."""

    id: int
    name_mi18n: str
    icon: str
    favor_level: int


class PlanetCodexCategory(APIModel):
    """Collection progress of a single codex category."""

    id: int
    name: str
    icon: str
    codex_type: int
    cur: int
    total: int


class PlanetCodexProgress(APIModel):
    """Overall codex collection progress."""

    cur: int
    total: int
    percent: float


class PlanetCodex(APIModel):
    """Petit Planet codex (collection) overview."""

    list: typing.Sequence[PlanetCodexCategory]
    total_progress: PlanetCodexProgress
    codex_score: int
    most_recent_score: int


class PlanetAchievement(APIModel):
    """Petit Planet achievement overview."""

    most_recent_score: int


class PlanetBackground(APIModel):
    """Record card background."""

    id: int
    url: str


class PlanetBackgrounds(APIModel):
    """Available and selected record card backgrounds."""

    list: typing.Sequence[PlanetBackground]
    current: PlanetBackground


class PlanetUserStats(APIModel):
    """Petit Planet battle chronicle overview."""

    info: PlanetUserInfo

    npc_list: typing.Sequence[PlanetNpcInfo]
    codex: PlanetCodex
    achievement: PlanetAchievement
    background: PlanetBackgrounds
