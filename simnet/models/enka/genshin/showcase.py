"""Public player information and the optional list of detailed builds."""

import re
from typing import Annotated

from pydantic import BeforeValidator, Field, StrictBool, StrictInt, StrictStr

from simnet.models.enka.base import EnkaModel, Integer, PositiveInt
from simnet.models.enka.genshin.character import GenshinCharacter
from simnet.utils.player import recognize_genshin_server


def parse_uid(value: object) -> int:
    """Accept canonical numeric Genshin UIDs from supported servers."""
    if not isinstance(value, int | str) or not re.fullmatch(r"[1-9][0-9]{8,9}", str(value)):
        raise ValueError("Invalid Genshin UID")
    uid = int(value)
    recognize_genshin_server(uid)
    return uid


class ProfilePicture(EnkaModel):
    id: Integer | None = None
    avatar_id: Integer | None = Field(None, alias="avatarId")
    costume_id: Integer | None = Field(None, alias="costumeId")


class CharacterPreview(EnkaModel):
    id: PositiveInt = Field(alias="avatarId")
    level: PositiveInt
    costume_id: Integer | None = Field(None, alias="costumeId")


class GenshinPlayer(EnkaModel):
    nickname: StrictStr
    level: PositiveInt | None = None
    signature: str = ""
    world_level: Integer | None = Field(None, alias="worldLevel")
    namecard_id: Integer | None = Field(None, alias="nameCardId")
    achievements: Integer | None = Field(None, alias="finishAchievementNum")
    abyss_floor: Integer | None = Field(None, alias="towerFloorIndex")
    abyss_chamber: Integer | None = Field(None, alias="towerLevelIndex")
    profile_picture: ProfilePicture | None = Field(None, alias="profilePicture")
    previews: list[CharacterPreview] = Field(default_factory=list, alias="showAvatarInfoList")
    namecard_ids: list[Integer] = Field(default_factory=list, alias="showNameCardIdList")


class GenshinShowcase(EnkaModel):
    """One UID response. The caller should wait at least ttl seconds before refreshing."""

    uid: Annotated[int, BeforeValidator(parse_uid)]
    ttl: StrictInt = Field(ge=0)
    player: GenshinPlayer = Field(alias="playerInfo")
    profile_unavailable: StrictBool = Field(False, alias="profileUnavailable")
    characters: list[GenshinCharacter] = Field(default_factory=list, alias="avatarInfoList")
