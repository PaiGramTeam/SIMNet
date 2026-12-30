import json

import pytest
from pydantic import ValidationError

from simnet.models.enka.genshin import GenshinCharacter, GenshinShowcase, StatUnit


@pytest.fixture
def character():
    return {
        "avatarId": 10000007,
        "skillDepotId": 704,
        "costumeId": 200701,
        "propMap": {
            "4001": {"type": 4001, "val": "90", "ival": "80"},
            "1002": {"type": 1002, "val": "6"},
        },
        "fightPropMap": {"2000": 18123.5, "20": 0.425, "28": 42, "99123": 1.25},
        "fetterInfo": {"expLevel": 10},
        "talentIdList": [71, 72, 73],
        "skillLevelMap": {"10067": 8, "10068": 9},
        "proudSkillExtraLevelMap": {"732": 3},
        "inherentProudSkillList": [73101],
        "enhancedProudSkillList": [85101],
        "equipList": [
            {
                "itemId": 33543,
                "reliquary": {"level": 21, "mainPropId": 14001, "appendPropIdList": [501203, 501223, 501203]},
                "flat": {
                    "itemType": "ITEM_RELIQUARY",
                    "equipType": "EQUIP_BRACER",
                    "rankLevel": 5,
                    "icon": "UI_RelicIcon_15032_4",
                    "setNameTextMapHash": "123456789",
                    "reliquaryMainstat": {"mainPropId": "FIGHT_PROP_HP", "statValue": 4780},
                    "reliquarySubstats": [
                        {"appendPropId": "FIGHT_PROP_CRITICAL", "statValue": 7.8},
                        {"appendPropId": "FIGHT_PROP_FUTURE", "statValue": 1.5, "newField": 2},
                    ],
                },
            },
            {
                "itemId": 11513,
                "weapon": {"level": 90, "promoteLevel": 6, "affixMap": {"111513": 4}},
                "flat": {
                    "itemType": "ITEM_WEAPON",
                    "rankLevel": 5,
                    "nameTextMapHash": "987654321",
                    "weaponStats": [{"appendPropId": "FIGHT_PROP_BASE_ATTACK", "statValue": 542}],
                },
            },
        ],
        "futureField": {"id": 7},
    }


def test_snapshot_round_trip_preserves_character_identity_and_new_fields(character):
    raw = {
        "uid": "800000001",
        "ttl": 42,
        "playerInfo": {
            "nickname": "Traveler",
            "level": 60,
            "worldLevel": 9,
            "showAvatarInfoList": [{"avatarId": 10000007, "level": 90}],
            "profilePicture": {"id": 12345},
            "futureBadge": 3,
        },
        "avatarInfoList": [character],
        "owner": {"username": "sample"},
    }
    showcase = GenshinShowcase.model_validate_json(json.dumps(raw))
    assert (showcase.uid, showcase.ttl) == (800000001, 42)
    assert (showcase.player.nickname, showcase.player.world_level) == ("Traveler", 9)
    assert showcase.player.previews[0].id == 10000007
    assert showcase.player.profile_picture.id == 12345
    assert not showcase.profile_unavailable
    saved = showcase.model_dump_json(by_alias=True, exclude_unset=True)
    stored = json.loads(saved)
    assert stored["owner"] == raw["owner"]
    assert stored["playerInfo"]["futureBadge"] == 3
    row = stored["avatarInfoList"][0]
    assert row["futureField"] == {"id": 7}
    assert row["equipList"][0]["flat"]["reliquarySubstats"][1]["newField"] == 2
    assert GenshinShowcase.model_validate_json(saved) == showcase
    avatar = GenshinCharacter.model_validate_json(json.dumps(row))
    assert avatar == showcase.characters[0]
    assert (avatar.id, avatar.skill_depot_id, avatar.costume_id) == (10000007, 704, 200701)
    assert (avatar.level, avatar.ascension, avatar.friendship) == (90, 6, 10)
    assert avatar.constellation_ids == [71, 72, 73]
    assert avatar.passive_ids == [73101]
    assert avatar.enhanced_passive_ids == [85101]


def test_skill_bonuses_use_group_ids_and_never_guess_missing_mappings(character):
    avatar = GenshinCharacter.model_validate(character)
    assert avatar.skill_levels == {10067: 8, 10068: 9}
    assert avatar.extra_skill_levels == {732: 3}
    assert [(s.id, s.base_level, s.extra_level, s.level) for s in avatar.skills] == [
        (10067, 8, None, None),
        (10068, 9, None, None),
    ]
    resolved = avatar.resolve_skills({10067: 732, 10068: 739})
    assert [(s.id, s.base_level, s.extra_level, s.level) for s in resolved] == [(10067, 8, 3, 11), (10068, 9, 0, 9)]
    assert avatar.resolve_skills({10067: 732})[1].level is None
    assert avatar.skill_levels[10067] == 8


def test_units_and_equipment_keep_source_values_and_roll_order(character):
    avatar = GenshinCharacter.model_validate(character)
    stats = avatar.stats
    assert (stats[2000].value, stats[2000].unit) == (18123.5, StatUnit.FLAT)
    assert (stats[20].value, stats[20].unit) == (0.425, StatUnit.RATIO)
    assert stats[28].unit is StatUnit.FLAT
    assert (stats[99123].id, stats[99123].value, stats[99123].unit) == (99123, 1.25, StatUnit.UNKNOWN)

    weapon = avatar.weapon
    assert (weapon.id, weapon.level, weapon.ascension, weapon.refinement) == (11513, 90, 6, 5)
    assert weapon.detail.name_hash == "987654321"
    assert weapon.detail.stats[0].unit is StatUnit.FLAT
    assert weapon.detail.stats[0].value == 542

    (artifact,) = avatar.artifacts
    assert (artifact.id, artifact.level, artifact.detail.slot) == (33543, 20, "EQUIP_BRACER")
    assert (artifact.detail.rarity, artifact.detail.set_hash) == (5, "123456789")
    assert artifact.append_prop_ids == [501203, 501223, 501203]
    assert artifact.data.main_prop_id == 14001
    main = artifact.detail.main_stat
    assert (main.id, main.value, main.unit) == ("FIGHT_PROP_HP", 4780, StatUnit.FLAT)
    critical, future = artifact.detail.substats
    assert (critical.id, critical.value, critical.unit) == ("FIGHT_PROP_CRITICAL", 7.8, StatUnit.PERCENT)
    assert (future.id, future.value, future.unit) == ("FIGHT_PROP_FUTURE", 1.5, StatUnit.UNKNOWN)


def test_unenhanced_equipment_without_rolls_or_refinements(character):
    artifact, weapon = character["equipList"]
    artifact["reliquary"] = {"level": 1}
    del artifact["flat"]["reliquarySubstats"]
    weapon["weapon"] = {"level": 1}
    character["equipList"] = [weapon, artifact]
    avatar = GenshinCharacter.model_validate(character)
    assert (avatar.weapon.refinement, avatar.weapon.ascension) == (1, 0)
    assert avatar.artifacts[0].level == 0
    assert avatar.artifacts[0].append_prop_ids == []
    assert avatar.artifacts[0].detail.substats == []


def test_sparse_legacy_snapshot_without_static_data():
    avatar = GenshinCharacter.model_validate(
        {
            "avatarId": 19999999,
            "propMap": {"4001": {"ival": "20"}, "1002": {"val": "0", "ival": "1"}},
            "fightPropMap": {"2001": 123},
            "skillLevelMap": {"123": 2},
        }
    )
    assert (avatar.level, avatar.ascension) == (20, 0)
    assert avatar.skills[0].level == 2
    assert avatar.constellation_ids == []
    assert avatar.weapon is None
    assert avatar.artifacts == []


def test_incomplete_and_unrecognized_items_survive_without_becoming_weapons_or_artifacts(character):
    items = [{"itemId": 1}, {"itemId": 2, "flat": {"itemType": "ITEM_NEW"}, "newData": {"id": 3}}]
    avatar = GenshinCharacter.model_validate({**character, "equipList": items})
    assert [item.id for item in avatar.equipment] == [1, 2]
    assert avatar.weapon is None
    assert avatar.artifacts == []
    assert json.loads(avatar.model_dump_json(by_alias=True, exclude_unset=True))["equipList"] == items


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("avatarId", True),
        ("propMap", {"4001": {"val": "invalid", "ival": "80"}}),
        ("propMap", {"4001": {"val": "0"}}),
        ("propMap", {"4001": {"val": True}}),
        ("propMap", {}),
        ("skillLevelMap", ["invalid"]),
        ("skillLevelMap", {"10067": True}),
        ("fightPropMap", {"20": float("nan")}),
        ("fightPropMap", {"20": True}),
        ("equipList", [{"itemId": 123, "weapon": {"level": 0}}]),
        ("equipList", [{"itemId": 123, "weapon": {"level": True}}]),
        ("equipList", [{"itemId": 123, "weapon": {"level": 1}, "reliquary": {"level": 1}}]),
        ("equipList", [{"itemId": 123, "weapon": {"level": 1}}] * 2),
        ("equipList", [{"itemId": 123, "flat": {"itemType": "ITEM_WEAPON"}}]),
        ("equipList", [{"itemId": 123, "reliquary": {"level": -1}}]),
    ],
)
def test_unusable_character_data_is_rejected(character, field, value):
    with pytest.raises(ValidationError):
        GenshinCharacter.model_validate({**character, field: value})
