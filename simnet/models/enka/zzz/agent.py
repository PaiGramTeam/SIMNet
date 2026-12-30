"""Agent and equipment snapshots in the units returned by Enka.Network."""

from typing import Self

from pydantic import AliasChoices, Field, StrictBool, model_validator

from simnet.models.enka.base import EnkaModel, Integer, NonNegativeInt, PositiveInt


class ZZZSkill(EnkaModel):
    index: NonNegativeInt = Field(alias="Index")
    base_level: NonNegativeInt = Field(alias="Level")


class ZZZWeapon(EnkaModel):
    id: PositiveInt = Field(alias="Id")
    uid: NonNegativeInt | None = Field(None, alias="Uid")
    level: NonNegativeInt = Field(alias="Level")
    break_level: NonNegativeInt = Field(0, alias="BreakLevel")
    phase: PositiveInt = Field(1, alias="UpgradeLevel")
    experience: NonNegativeInt = Field(0, alias="Exp")
    locked: StrictBool = Field(False, alias="IsLocked")
    available: StrictBool = Field(False, alias="IsAvailable")


class ZZZDiscStat(EnkaModel):
    """Raw base value per roll. Main stats instead scale with disc level and rarity."""

    id: PositiveInt = Field(alias="PropertyId")
    value: Integer = Field(alias="PropertyValue")
    rolls: PositiveInt = Field(1, alias="PropertyLevel")


class ZZZDisc(EnkaModel):
    id: PositiveInt = Field(alias="Id")
    uid: NonNegativeInt | None = Field(None, alias="Uid")
    level: NonNegativeInt = Field(alias="Level")
    break_level: NonNegativeInt = Field(0, alias="BreakLevel")
    experience: NonNegativeInt = Field(0, alias="Exp")
    main_stats: list[ZZZDiscStat] = Field(
        alias="MainPropertyList", validation_alias=AliasChoices("MainPropertyList", "MainStatList"), min_length=1
    )
    substats: list[ZZZDiscStat] = Field(default_factory=list, alias="RandomPropertyList")
    locked: StrictBool = Field(False, alias="IsLocked")
    available: StrictBool = Field(False, alias="IsAvailable")
    trash: StrictBool = Field(False, alias="IsTrash")


class ZZZEquippedDisc(EnkaModel):
    slot: PositiveInt = Field(alias="Slot", le=6)
    disc: ZZZDisc = Field(alias="Equipment")


class ZZZAgent(EnkaModel):
    """One agent, with original skill levels and drive disc slots preserved."""

    id: PositiveInt = Field(alias="Id")
    level: PositiveInt = Field(alias="Level")
    promotion: PositiveInt = Field(1, alias="PromotionLevel")
    experience: NonNegativeInt = Field(0, alias="Exp")
    mindscape: NonNegativeInt = Field(0, alias="TalentLevel")
    skin_id: NonNegativeInt = Field(0, alias="SkinId")
    core_enhancement: NonNegativeInt = Field(0, alias="CoreSkillEnhancement")
    mindscape_toggles: list[StrictBool] = Field(default_factory=list, alias="TalentToggleList")
    reward_ids: list[NonNegativeInt] = Field(default_factory=list, alias="ClaimedRewardList")
    weapon_effect: NonNegativeInt = Field(0, alias="WeaponEffectState")
    obtained_at: NonNegativeInt | None = Field(None, alias="ObtainmentTimestamp")
    hidden: StrictBool = Field(False, alias="IsHidden")
    skills: list[ZZZSkill] = Field(default_factory=list, alias="SkillLevelList")
    weapon: ZZZWeapon | None = Field(None, alias="Weapon")
    discs: list[ZZZEquippedDisc] = Field(default_factory=list, alias="EquippedList")

    @model_validator(mode="after")
    def _check_slots(self) -> Self:
        if len({item.slot for item in self.discs}) != len(self.discs):
            raise ValueError("Duplicate drive disc slot")
        if len({skill.index for skill in self.skills}) != len(self.skills):
            raise ValueError("Duplicate agent skill index")
        return self

    @property
    def skill_levels(self) -> dict[int, int]:
        """Apply M3 and M5 only to the five ordinary combat skills."""
        bonus = 2 * (int(self.mindscape >= 3) + int(self.mindscape >= 5))
        return {
            skill.index: skill.base_level + (bonus if skill.index in (0, 1, 2, 3, 6) else 0) for skill in self.skills
        }
