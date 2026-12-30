"""Star Rail showcase builds, preserving trace levels and the raw relic roll counters."""

from typing import Self

from pydantic import Field, StrictBool, model_validator

from simnet.models.enka.base import EnkaModel, NonNegativeInt, PositiveInt


class StarRailTrace(EnkaModel):
    point_id: PositiveInt = Field(alias="pointId")
    level: NonNegativeInt = 0


class StarRailLightCone(EnkaModel):
    tid: PositiveInt
    level: PositiveInt = 1
    promotion: NonNegativeInt = 0
    rank: PositiveInt = 1


class StarRailSubAffix(EnkaModel):
    """Count includes the initial roll. Step is its cumulative quality bonus, not the upgrade count."""

    id: PositiveInt = Field(alias="affixId")
    count: PositiveInt = Field(alias="cnt")
    step: NonNegativeInt = 0


class StarRailRelic(EnkaModel):
    tid: PositiveInt
    slot: PositiveInt = Field(alias="type")
    level: NonNegativeInt = 0
    main_affix_id: PositiveInt = Field(alias="mainAffixId")
    sub_affixes: list[StarRailSubAffix] = Field(default_factory=list, alias="subAffixList")


class StarRailCharacter(EnkaModel):
    avatar_id: PositiveInt = Field(alias="avatarId")
    level: PositiveInt
    position: NonNegativeInt = Field(0, alias="pos")
    rank: NonNegativeInt = 0
    promotion: NonNegativeInt = 0
    enhanced_id: NonNegativeInt = Field(0, alias="enhancedId")
    is_assist: StrictBool = Field(False, alias="_assist")
    equipment: StarRailLightCone | None = None
    traces: list[StarRailTrace] = Field(default_factory=list, alias="skillTreeList")
    relics: list[StarRailRelic] = Field(default_factory=list, alias="relicList")

    @model_validator(mode="after")
    def _check_build(self) -> Self:
        if len({r.slot for r in self.relics}) != len(self.relics):
            raise ValueError("Duplicate Star Rail relic slot")
        if len({t.point_id for t in self.traces}) != len(self.traces):
            raise ValueError("Duplicate Star Rail trace")
        return self
