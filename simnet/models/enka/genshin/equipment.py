"""Genshin weapons and artifacts with their original roll and affix IDs."""

from typing import Literal, Self

from pydantic import Field, model_validator

from simnet.models.enka.base import EnkaModel, Integer, NonNegativeInt, PositiveInt
from simnet.models.enka.genshin.stats import ArtifactMainStat, EquipmentStat


class EquipmentDetail(EnkaModel):
    name_hash: str | None = Field(None, alias="nameTextMapHash")
    rarity: PositiveInt | None = Field(None, alias="rankLevel")
    icon: str | None = None


class GenshinEquipment(EnkaModel):
    """Preserve ID-only snapshots and future item kinds without masking broken known items."""

    id: PositiveInt = Field(alias="itemId")

    @model_validator(mode="after")
    def _check_item_kind(self) -> Self:
        # A recognized payload must have been consumed by exactly one typed subclass.
        remaining = self.model_extra or {}
        if "weapon" in remaining or "reliquary" in remaining:
            raise ValueError("Invalid or ambiguous equipment data")
        flat = remaining.get("flat", {})
        if not isinstance(flat, dict) or flat.get("itemType") in ("ITEM_WEAPON", "ITEM_RELIQUARY"):
            raise ValueError("Missing data for known equipment type")
        return self


class WeaponDetail(EquipmentDetail):
    item_type: Literal["ITEM_WEAPON"] = Field("ITEM_WEAPON", alias="itemType")
    stats: list[EquipmentStat] = Field(default_factory=list, alias="weaponStats")


class WeaponData(EnkaModel):
    level: PositiveInt
    ascension: NonNegativeInt = Field(0, alias="promoteLevel")
    affixes: dict[Integer, NonNegativeInt] = Field(default_factory=dict, alias="affixMap")


class GenshinWeapon(GenshinEquipment):
    data: WeaponData = Field(alias="weapon")
    detail: WeaponDetail = Field(default_factory=WeaponDetail, alias="flat")

    @property
    def level(self) -> int:
        return self.data.level

    @property
    def ascension(self) -> int:
        return self.data.ascension

    @property
    def refinement(self) -> int:
        """The first refinement is encoded as zero or an omitted affix map."""
        return 1 + next(iter(self.data.affixes.values()), 0)


class ArtifactDetail(EquipmentDetail):
    item_type: Literal["ITEM_RELIQUARY"] = Field("ITEM_RELIQUARY", alias="itemType")
    slot: str = Field(alias="equipType")
    set_hash: str | None = Field(None, alias="setNameTextMapHash")
    main_stat: ArtifactMainStat = Field(alias="reliquaryMainstat")
    substats: list[EquipmentStat] = Field(default_factory=list, alias="reliquarySubstats")


class ArtifactData(EnkaModel):
    level: PositiveInt
    main_prop_id: Integer | None = Field(None, alias="mainPropId")
    append_prop_ids: list[Integer] = Field(default_factory=list, alias="appendPropIdList")


class GenshinArtifact(GenshinEquipment):
    data: ArtifactData = Field(alias="reliquary")
    detail: ArtifactDetail = Field(alias="flat")

    @property
    def level(self) -> int:
        """An unenhanced artifact is encoded as level one."""
        return self.data.level - 1

    @property
    def append_prop_ids(self) -> list[int]:
        """Initial and upgraded rolls in source order, including repeated IDs."""
        return self.data.append_prop_ids
