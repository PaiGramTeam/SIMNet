"""Public Zenless Zone Zero profile and agent showcase."""

import re
from typing import Annotated, Self

from pydantic import BeforeValidator, Field, StrictInt, StrictStr, model_validator

from simnet.models.enka.base import EnkaModel, NonNegativeInt, PositiveInt
from simnet.models.enka.zzz.agent import ZZZAgent
from simnet.utils.player import recognize_zzz_server


def parse_uid(value: object) -> int:
    """Validate mainland and overseas Zenless Zone Zero UIDs."""
    if not isinstance(value, int | str) or not re.fullmatch(r"[1-9][0-9]{7}(?:[0-9]{2})?", str(value)):
        raise ValueError("Invalid Zenless Zone Zero UID")
    uid = int(value)
    recognize_zzz_server(uid)
    return uid


class ZZZProfile(EnkaModel):
    uid: PositiveInt | None = Field(None, alias="Uid")
    nickname: StrictStr = Field(alias="Nickname")
    level: PositiveInt | None = Field(None, alias="Level")
    profile_id: NonNegativeInt | None = Field(None, alias="ProfileId")
    title: NonNegativeInt | None = Field(None, alias="Title")
    card_id: NonNegativeInt | None = Field(None, alias="CallingCardId")
    avatar_id: NonNegativeInt | None = Field(None, alias="AvatarId")


class ZZZMedal(EnkaModel):
    type: NonNegativeInt = Field(alias="MedalType")
    value: NonNegativeInt = Field(alias="Value")
    icon: NonNegativeInt = Field(alias="MedalIcon")


class ZZZSocial(EnkaModel):
    profile: ZZZProfile = Field(alias="ProfileDetail")
    signature: str = Field("", alias="Desc")
    medals: list[ZZZMedal] = Field(default_factory=list, alias="MedalList")


class ZZZShowcaseDetail(EnkaModel):
    agents: list[ZZZAgent] = Field(default_factory=list, alias="AvatarList")


class ZZZPlayer(EnkaModel):
    social: ZZZSocial = Field(alias="SocialDetail")
    showcase: ZZZShowcaseDetail = Field(default_factory=ZZZShowcaseDetail, alias="ShowcaseDetail")


class ZZZShowcase(EnkaModel):
    """Public build data. Honor ttl seconds before requesting this UID again."""

    uid: Annotated[int, BeforeValidator(parse_uid)]
    ttl: StrictInt = Field(ge=0)
    region: str | None = None
    player: ZZZPlayer = Field(alias="PlayerInfo")

    @model_validator(mode="after")
    def _check_identity(self) -> Self:
        if self.profile.uid is not None and self.profile.uid != self.uid:
            raise ValueError("Mismatched Zenless Zone Zero profile UID")
        ids = [agent.id for agent in self.agents]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate showcased agent")
        return self

    @property
    def profile(self) -> ZZZProfile:
        return self.player.social.profile

    @property
    def agents(self) -> list[ZZZAgent]:
        """Only agents visible to other players are eligible for display."""
        return [agent for agent in self.player.showcase.agents if not agent.hidden]
