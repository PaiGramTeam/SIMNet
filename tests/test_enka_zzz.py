import httpx2
import pytest

from simnet import EnkaClient
from simnet.errors import EnkaInvalidResponse, EnkaInvalidUID, EnkaRateLimited
from simnet.models.enka.zzz import ZZZAgent, ZZZShowcase

UID = 1300000001


def showcase(uid=UID):
    return {
        "uid": str(uid),
        "ttl": 60,
        "region": "Asia",
        "PlayerInfo": {
            "SocialDetail": {
                "ProfileDetail": {"Uid": uid, "Nickname": "Proxy", "Level": 60},
                "MedalList": [{"MedalType": 1, "MedalIcon": 7, "Value": 12}],
            },
            "ShowcaseDetail": {
                "AvatarList": [
                    {
                        "Id": 1011,
                        "Level": 60,
                        "PromotionLevel": 6,
                        "TalentLevel": 5,
                        "CoreSkillEnhancement": 6,
                        "Weapon": {"Id": 14102, "Uid": 91, "Level": 60, "BreakLevel": 5, "UpgradeLevel": 2},
                        "SkillLevelList": [
                            {"Index": 5, "Level": 7},
                            {"Index": 0, "Level": 9},
                            {"Index": 88, "Level": 1},
                        ],
                        "EquippedList": [
                            {
                                "Slot": 1,
                                "Equipment": {
                                    "Id": 31041,
                                    "Uid": 17,
                                    "Level": 15,
                                    "MainPropertyList": [{"PropertyId": 11103, "PropertyValue": 550}],
                                    "RandomPropertyList": [
                                        {"PropertyId": 20103, "PropertyLevel": 2, "PropertyValue": 240}
                                    ],
                                    "FutureField": [1, 2],
                                },
                            }
                        ],
                    },
                    {"Id": 9999, "Level": 1, "IsHidden": True},
                ]
            },
        },
    }


async def test_public_zzz_showcase_round_trip_and_cross_game_isolation():
    def respond(request):
        assert "cookie" not in request.headers
        assert "authorization" not in request.headers
        assert "ds" not in request.headers
        assert not any(key.startswith("x-rpc-") for key in request.headers)
        assert request.headers["user-agent"] == "Sample/1.0"
        if request.url.path == "/api/uid/800000001/":
            return httpx2.Response(
                200,
                json={"uid": 800000001, "ttl": 30, "playerInfo": {"nickname": "Player"}},
                headers={"Set-Cookie": "session=example; Path=/"},
            )
        assert str(request.url) == "https://enka.network/api/zzz/uid/1300000001"
        return httpx2.Response(200, json=showcase())

    async with EnkaClient(transport=httpx2.MockTransport(respond), user_agent="Sample/1.0") as client:
        await client.get_genshin_showcase("800000001")
        result = await client.get_zzz_showcase(str(UID))
    assert (result.uid, result.ttl, result.profile.nickname) == (UID, 60, "Proxy")
    assert result.player.social.medals[0].value == 12
    (agent,) = result.agents
    assert agent.id == 1011
    assert agent.weapon is not None
    assert (agent.weapon.id, agent.weapon.uid, agent.weapon.phase, agent.weapon.break_level) == (14102, 91, 2, 5)
    assert agent.skill_levels == {0: 13, 5: 7, 88: 1}
    (item,) = agent.discs
    assert (item.slot, item.disc.uid, item.disc.main_stats[0].value) == (1, 17, 550)
    assert (item.disc.substats[0].rolls, item.disc.substats[0].value) == (2, 240)
    assert ZZZAgent.model_validate_json(agent.model_dump_json(by_alias=True, exclude_unset=True)) == agent
    assert ZZZShowcase.model_validate_json(result.model_dump_json(by_alias=True, exclude_unset=True)) == result
    assert result.model_dump(by_alias=True, exclude_unset=True) == showcase() | {"uid": UID}


@pytest.mark.parametrize(("rank", "level"), [(2, 9), (3, 11), (4, 11), (5, 13)])
def test_mindscape_preserves_core_and_raw_skills(rank, level):
    row = showcase()["PlayerInfo"]["ShowcaseDetail"]["AvatarList"][0]
    row["TalentLevel"] = rank
    row["Weapon"] = {"Id": 12006, "Level": 0}
    disc = row["EquippedList"][0]["Equipment"]
    disc["MainStatList"] = disc.pop("MainPropertyList")
    agent = ZZZAgent.model_validate(row)
    assert agent.skill_levels == {0: level, 5: 7, 88: 1}
    assert agent.skills[1].base_level == 9
    assert agent.discs[0].disc.main_stats[0].id == 11103


async def test_empty_mainland_showcase_and_rate_limit():
    def respond(request):
        if request.url.path.endswith("/10000001"):
            body = showcase(10000001)
            del body["PlayerInfo"]["ShowcaseDetail"]
            return httpx2.Response(200, json=body)
        return httpx2.Response(429, text="Busy")

    async with EnkaClient(transport=httpx2.MockTransport(respond)) as client:
        assert (await client.get_zzz_showcase(10000001)).agents == []
        with pytest.raises(EnkaRateLimited):
            await client.get_zzz_showcase(UID)


@pytest.mark.parametrize("uid", [True, " 10000001", "01000001", 800000001, 1900000001, "1300000001/"])
async def test_invalid_zzz_uid_is_local(uid):
    async with EnkaClient(transport=httpx2.MockTransport(lambda request: pytest.fail("Unexpected request"))) as client:
        with pytest.raises(EnkaInvalidUID):
            await client.get_zzz_showcase(uid)


@pytest.mark.parametrize("issue", ["uid", "profile", "duplicate", "slot", "ttl", "level", "rolls"])
async def test_invalid_or_inconsistent_snapshots_are_rejected(issue):
    body = showcase(UID + 1 if issue == "uid" else UID)
    agents = body["PlayerInfo"]["ShowcaseDetail"]["AvatarList"]
    first = agents[0]
    match issue:
        case "profile":
            body["PlayerInfo"]["SocialDetail"]["ProfileDetail"]["Uid"] = UID + 1
        case "duplicate":
            agents.append(first)
        case "slot":
            first["EquippedList"] *= 2
        case "ttl":
            body["ttl"] = -1
        case "level":
            first["Level"] = True
        case "rolls":
            first["EquippedList"][0]["Equipment"]["RandomPropertyList"][0]["PropertyLevel"] = -1

    async with EnkaClient(transport=httpx2.MockTransport(lambda request: httpx2.Response(200, json=body))) as client:
        with pytest.raises(EnkaInvalidResponse):
            await client.get_zzz_showcase(UID)
