"""Public character builds without static game tables or translated strings."""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import Field, StrictFloat, field_validator

from simnet.models.enka.base import EnkaModel, Integer, NonNegativeInt, PositiveInt
from simnet.models.enka.genshin.equipment import GenshinArtifact, GenshinEquipment, GenshinWeapon
from simnet.models.enka.genshin.stats import FightStat


class CharacterProperty(EnkaModel):
    val: Integer | None = None
    ival: Integer | None = None

    @property
    def value(self) -> int:
        """Prefer the documented value, including zero, over the legacy integer field."""
        return self.val if self.val is not None else self.ival or 0


class Friendship(EnkaModel):
    level: NonNegativeInt = Field(alias="expLevel")


@dataclass(frozen=True, slots=True)
class GenshinSkill:
    """An unresolved bonus leaves the final level unknown."""

    id: int
    base_level: int
    extra_level: int | None

    @property
    def level(self) -> int | None:
        return None if self.extra_level is None else self.base_level + self.extra_level


class GenshinCharacter(EnkaModel):
    """A single character snapshot, identified by avatar ID and skill depot."""

    id: PositiveInt = Field(alias="avatarId")
    skill_depot_id: Integer | None = Field(None, alias="skillDepotId")
    costume_id: Integer | None = Field(None, alias="costumeId")
    properties: dict[Integer, CharacterProperty] = Field(alias="propMap")
    fight_properties: dict[Integer, StrictFloat] = Field(alias="fightPropMap")
    fetter_info: Friendship | None = Field(None, alias="fetterInfo")
    constellation_ids: list[Integer] = Field(default_factory=list, alias="talentIdList")
    skill_levels: dict[Integer, NonNegativeInt] = Field(default_factory=dict, alias="skillLevelMap")
    extra_skill_levels: dict[Integer, NonNegativeInt] = Field(default_factory=dict, alias="proudSkillExtraLevelMap")
    passive_ids: list[Integer] = Field(default_factory=list, alias="inherentProudSkillList")
    enhanced_passive_ids: list[Integer] = Field(default_factory=list, alias="enhancedProudSkillList")
    equipment: list[GenshinWeapon | GenshinArtifact | GenshinEquipment] = Field(default_factory=list, alias="equipList")

    @field_validator("properties")
    @classmethod
    def _validate_progression(cls, props: dict[int, CharacterProperty]) -> dict[int, CharacterProperty]:
        if 4001 not in props or props[4001].value < 1:
            raise ValueError("Missing or invalid character level")
        if 1002 in props and props[1002].value < 0:
            raise ValueError("Invalid character ascension")
        return props

    @field_validator("equipment")
    @classmethod
    def _validate_weapons(cls, equipment: list[GenshinEquipment]) -> list[GenshinEquipment]:
        if sum(isinstance(item, GenshinWeapon) for item in equipment) > 1:
            raise ValueError("Multiple weapons equipped by one character")
        return equipment

    @property
    def level(self) -> int:
        return self.properties[4001].value

    @property
    def ascension(self) -> int:
        return self.properties[1002].value if 1002 in self.properties else 0

    @property
    def friendship(self) -> int | None:
        return self.fetter_info.level if self.fetter_info else None

    @property
    def skills(self) -> list[GenshinSkill]:
        """Base levels in response order. Use resolve_skills to apply group bonuses."""
        return self.resolve_skills({})

    def resolve_skills(self, proud_groups: Mapping[int, int]) -> list[GenshinSkill]:
        """Apply bonuses by proud skill group, using the caller's skill ID to group ID mapping."""
        skills = []
        unresolved = None if self.extra_skill_levels else 0
        for skill_id, base in self.skill_levels.items():
            group = proud_groups.get(skill_id)
            extra = unresolved if group is None else self.extra_skill_levels.get(group, 0)
            skills.append(GenshinSkill(skill_id, base, extra))
        return skills

    @property
    def stats(self) -> dict[int, FightStat]:
        return {key: FightStat(key, value) for key, value in self.fight_properties.items()}

    @property
    def weapon(self) -> GenshinWeapon | None:
        return next((item for item in self.equipment if isinstance(item, GenshinWeapon)), None)

    @property
    def artifacts(self) -> list[GenshinArtifact]:
        return [item for item in self.equipment if isinstance(item, GenshinArtifact)]
