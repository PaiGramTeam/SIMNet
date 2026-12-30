"""Units for combat properties and equipment rolls, without localized labels."""

from dataclasses import dataclass
from enum import StrEnum

from pydantic import Field, StrictFloat, StrictStr

from simnet.models.enka.base import EnkaModel


class StatUnit(StrEnum):
    """A 10% bonus is 0.1 in a ratio and 10 in a percentage."""

    FLAT = "flat"
    RATIO = "ratio"
    PERCENT = "percent"
    UNKNOWN = "unknown"


_FLAT_STATS = {1, 2, 4, 5, 7, 8, 10, 28, *range(70, 79), *range(1000, 1008), 1010, *range(2000, 2004)}
_RATIO_STATS = {3, 6, 9, 11, *range(20, 28), 29, 30, *range(40, 47), *range(50, 57), 80, 81, *range(3025, 3047)}
_FLAT_AFFIXES = {
    "FIGHT_PROP_BASE_ATTACK",
    "FIGHT_PROP_HP",
    "FIGHT_PROP_ATTACK",
    "FIGHT_PROP_DEFENSE",
    "FIGHT_PROP_ELEMENT_MASTERY",
}
_PERCENT_AFFIXES = {
    "FIGHT_PROP_HP_PERCENT",
    "FIGHT_PROP_ATTACK_PERCENT",
    "FIGHT_PROP_DEFENSE_PERCENT",
    "FIGHT_PROP_CRITICAL",
    "FIGHT_PROP_CRITICAL_HURT",
    "FIGHT_PROP_CHARGE_EFFICIENCY",
    "FIGHT_PROP_HEAL_ADD",
    "FIGHT_PROP_PHYSICAL_ADD_HURT",
    "FIGHT_PROP_FIRE_ADD_HURT",
    "FIGHT_PROP_ELEC_ADD_HURT",
    "FIGHT_PROP_WATER_ADD_HURT",
    "FIGHT_PROP_WIND_ADD_HURT",
    "FIGHT_PROP_ICE_ADD_HURT",
    "FIGHT_PROP_ROCK_ADD_HURT",
    "FIGHT_PROP_GRASS_ADD_HURT",
}


@dataclass(frozen=True, slots=True)
class FightStat:
    """One unscaled value from the character's combat property map."""

    id: int
    value: float

    @property
    def unit(self) -> StatUnit:
        if self.id in _RATIO_STATS:
            return StatUnit.RATIO
        if self.id in _FLAT_STATS:
            return StatUnit.FLAT
        return StatUnit.UNKNOWN


class EquipmentStat(EnkaModel):
    """Weapon stat or artifact substat, in the units reported by Enka."""

    id: StrictStr = Field(alias="appendPropId")
    value: StrictFloat = Field(alias="statValue")

    @property
    def unit(self) -> StatUnit:
        if self.id in _PERCENT_AFFIXES:
            return StatUnit.PERCENT
        if self.id in _FLAT_AFFIXES:
            return StatUnit.FLAT
        return StatUnit.UNKNOWN


class ArtifactMainStat(EquipmentStat):
    id: StrictStr = Field(alias="mainPropId")
