import httpx2
import pytest

from simnet import EnkaClient
from simnet.errors import EnkaInvalidResponse, EnkaInvalidUID, EnkaRateLimited
from simnet.models.enka.starrail import StarRailCharacter, StarRailShowcase

UID = 800000001


def showcase():
    return {
        "uid": str(UID),
        "ttl": 90,
        "region": "Asia",
        "detailInfo": {
            "uid": UID,
            "level": 70,
            "nickname": "Trailblazer",
            "headIcon": 200001,
            "isDisplayAvatar": True,
            "avatarDetailList": [
                {
                    "avatarId": 1102,
                    "level": 80,
                    "_assist": True,
                    "rank": 2,
                    "promotion": 6,
                    "enhancedId": 1,
                    "skillTreeList": [{"pointId": 1102001, "level": 6}, {"pointId": 1102002, "level": 10}],
                    "equipment": {"tid": 23001, "rank": 2, "level": 80, "promotion": 6},
                    "relicList": [
                        {
                            "tid": 63145,
                            "type": 5,
                            "mainAffixId": 7,
                            "level": 15,
                            "subAffixList": [{"affixId": 8, "cnt": 3, "step": 4}, {"affixId": 5, "cnt": 1}],
                            "_flat": {"setID": 314, "props": [{"type": "CriticalChance", "value": 0.09}]},
                        },
                        {"tid": 31021, "type": 1, "mainAffixId": 1},
                    ],
                },
                {"avatarId": 9999, "level": 1, "future": "preserved"},
            ],
        },
    }


async def test_public_starrail_request_and_offline_build_round_trip():
    def respond(request):
        assert not {"authorization", "cookie", "ds"}.intersection(request.headers)
        assert not any(k.startswith("x-rpc-") for k in request.headers)
        assert request.headers["user-agent"] == "Demo/1.0"
        assert str(request.url) == f"https://enka.network/api/hsr/uid/{UID}"
        return httpx2.Response(200, json=showcase(), headers={"Set-Cookie": "example=1; Path=/"})

    async with EnkaClient(transport=httpx2.MockTransport(respond), user_agent="Demo/1.0") as client:
        result = await client.get_starrail_showcase(str(UID))
        assert await client.get_starrail_showcase(UID) == result
    assert (result.uid, result.ttl, result.player.nickname) == (UID, 90, "Trailblazer")
    support, other = result.characters
    assert result.support == [support]
    assert (other.avatar_id, other.rank, other.equipment, other.relics) == (9999, 0, None, [])
    assert (support.avatar_id, support.rank, support.promotion, support.enhanced_id) == (1102, 2, 6, 1)
    assert [(t.point_id, t.level) for t in support.traces] == [(1102001, 6), (1102002, 10)]
    cone = support.equipment
    assert cone is not None
    assert (cone.tid, cone.level, cone.rank, cone.promotion) == (23001, 80, 2, 6)
    ornament, head = support.relics
    assert (ornament.slot, ornament.main_affix_id, head.level) == (5, 7, 0)
    assert [(s.id, s.count, s.step) for s in ornament.sub_affixes] == [(8, 3, 4), (5, 1, 0)]
    assert StarRailCharacter.model_validate_json(support.model_dump_json(by_alias=True, exclude_unset=True)) == support
    assert StarRailShowcase.model_validate_json(result.model_dump_json(by_alias=True, exclude_unset=True)) == result
    assert result.model_dump(by_alias=True, exclude_unset=True) == showcase() | {"uid": UID}


def test_support_overlap_and_visibility():
    body = showcase()
    info = body["detailInfo"]
    info["assistAvatarList"] = [{"avatarId": 1102, "level": 70}, {"avatarId": 1003, "level": 60}]
    result = StarRailShowcase.model_validate(body)
    assert [(a.avatar_id, a.level) for a in result.characters] == [(1102, 70), (9999, 1), (1003, 60)]
    assert [a.avatar_id for a in result.support] == [1102, 1003]
    info["isDisplayAvatar"] = False
    assert [a.avatar_id for a in StarRailShowcase.model_validate(body).characters] == [1102, 1003]
    del info["avatarDetailList"], info["assistAvatarList"]
    assert StarRailShowcase.model_validate(body).characters == []


@pytest.mark.parametrize("uid", [None, True, 80000000, 800000001.0, "0800000001", "800000001/", "400000001"])
async def test_invalid_uid_never_sends_a_request(uid):
    async with EnkaClient(transport=httpx2.MockTransport(lambda _: pytest.fail("Unexpected request"))) as client:
        with pytest.raises(EnkaInvalidUID):
            await client.get_starrail_showcase(uid)


@pytest.mark.parametrize("invalid", ["uid", "profile", "ttl", "slot", "trace", "count", "assist"])
async def test_invalid_identity_or_build_fails_at_the_client_boundary(invalid):
    body = showcase()
    info = body["detailInfo"]
    build = info["avatarDetailList"][0]
    if invalid == "uid":
        body["uid"] = info["uid"] = UID + 1
    elif invalid == "profile":
        info["uid"] = UID + 1
    elif invalid == "slot":
        build["relicList"][1]["type"] = 5
    elif invalid == "trace":
        build["skillTreeList"][1]["pointId"] = 1102001
    elif invalid == "count":
        build["relicList"][0]["subAffixList"][0]["cnt"] = 0
    elif invalid == "assist":
        build["_assist"] = "false"
    else:
        body["ttl"] = -1
    async with EnkaClient(transport=httpx2.MockTransport(lambda _: httpx2.Response(200, json=body))) as client:
        with pytest.raises(EnkaInvalidResponse):
            await client.get_starrail_showcase(UID)


async def test_starrail_rate_limit_uses_shared_enka_errors():
    async with EnkaClient(transport=httpx2.MockTransport(lambda _: httpx2.Response(429))) as client:
        with pytest.raises(EnkaRateLimited):
            await client.get_starrail_showcase(100000001)
