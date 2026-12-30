"""Public Honkai: Star Rail player and support characters."""

import re
from typing import Annotated, Self

from pydantic import BeforeValidator, Field, StrictBool, StrictInt, StrictStr, model_validator

from simnet.models.enka.base import EnkaModel, NonNegativeInt, PositiveInt
from simnet.models.enka.starrail.character import StarRailCharacter
from simnet.utils.player import recognize_starrail_server


def parse_uid(value: object) -> int:
    """Accept canonical Star Rail UIDs from supported servers."""
    if not isinstance(value, int | str) or not re.fullmatch(r"[1-9][0-9]{8,9}", str(value)):
        raise ValueError("Invalid Star Rail UID")
    uid = int(value)
    recognize_starrail_server(uid)
    return uid


class StarRailPlayer(EnkaModel):
    uid: PositiveInt
    nickname: StrictStr
    level: PositiveInt
    signature: StrictStr = ""
    head_icon: NonNegativeInt | None = Field(None, alias="headIcon")
    world_level: NonNegativeInt = Field(0, alias="worldLevel")
    is_display_avatar: StrictBool | None = Field(None, alias="isDisplayAvatar")
    avatars: list[StarRailCharacter] = Field(default_factory=list, alias="avatarDetailList")
    assists: list[StarRailCharacter] = Field(default_factory=list, alias="assistAvatarList")


class StarRailShowcase(EnkaModel):
    """One public UID response. Wait at least ttl seconds before the next lookup."""

    uid: Annotated[int, BeforeValidator(parse_uid)]
    ttl: StrictInt = Field(ge=0)
    region: str | None = None
    player: StarRailPlayer = Field(alias="detailInfo")

    @model_validator(mode="after")
    def _check_identity(self) -> Self:
        if self.uid != self.player.uid:
            raise ValueError("Mismatched Star Rail profile UID")
        return self

    @property
    def support(self) -> list[StarRailCharacter]:
        """Enka marks support builds in the showcase. Raw snapshots may list them separately."""
        members = {a.avatar_id: a for a in self.player.avatars if a.is_assist}
        members.update((a.avatar_id, a) for a in self.player.assists)
        return list(members.values())

    @property
    def characters(self) -> list[StarRailCharacter]:
        """Public builds in display order, with support builds taking precedence on overlap."""
        if self.player.is_display_avatar is False:
            return self.support
        members = {a.avatar_id: a for a in self.player.avatars}
        members.update((a.avatar_id, a) for a in self.support)
        return list(members.values())
