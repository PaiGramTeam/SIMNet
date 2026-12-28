"""Offline daily reward contracts at the HTTP boundary."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from simnet import GenshinClient, Region, StarRailClient, ZZZClient
from simnet.errors import AlreadyClaimed, GeetestChallengeFailed, GeetestTriggered, InvalidCookies, NeedChallenge


def response(data=None, *, retcode=0):
    return SimpleNamespace(is_error=False, json=lambda: {"retcode": retcode, "data": data})


@pytest.mark.parametrize(
    ("client_type", "region", "player", "path"),
    [
        (GenshinClient, Region.CHINESE, 100000001, "/event/luna/hk4e"),
        (GenshinClient, Region.OVERSEAS, 800000001, "/event/sol"),
        (StarRailClient, Region.CHINESE, 100000001, "/event/luna"),
        (ZZZClient, Region.CHINESE, 10000001, "/event/luna/zzz"),
    ],
)
async def test_daily_calendar_routes(client_type, region, player, path, monkeypatch):
    request = AsyncMock(side_effect=[response({"is_sign": True, "total_sign_day": 3}), response({"awards": []})])
    async with client_type(player_id=player, region=region) as client:
        monkeypatch.setattr(client, "request", request)
        info = await client.get_reward_info()
        assert info.signed_in
        assert info.claimed_rewards == 3
        assert await client.get_monthly_rewards() == []
    assert [(c.args[0], c.args[1].path) for c in request.await_args_list] == [
        ("GET", f"{path}/info"),
        ("GET", f"{path}/home"),
    ]


@pytest.mark.parametrize("region", [Region.CHINESE, Region.OVERSEAS])
async def test_new_and_failed_verification_are_distinct(region, monkeypatch):
    result = {"success": 1, "gt": "fixture", "challenge": "example"}
    body = result if region == Region.CHINESE else {"gt_result": result}
    request = AsyncMock(return_value=response(body))
    async with GenshinClient(player_id=100000001, region=region) as client:
        monkeypatch.setattr(client, "request", request)
        with pytest.raises(GeetestTriggered):
            await client.claim_daily_reward(reward=False)
        with pytest.raises(GeetestChallengeFailed):
            await client.claim_daily_reward(reward=False, challenge="example", validate="fixture")
    assert request.await_count == 2


@pytest.mark.parametrize(
    ("code", "exception"), [(-5003, AlreadyClaimed), (1034, NeedChallenge), (-100, InvalidCookies)]
)
async def test_terminal_outcomes_do_not_resubmit(code, exception, monkeypatch):
    request = AsyncMock(return_value=response(retcode=code))
    async with GenshinClient(player_id=100000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", request)
        with pytest.raises(exception) as error:
            await client.claim_daily_reward()
    assert type(error.value) is exception
    request.assert_awaited_once()


@pytest.mark.parametrize(
    ("body", "exception"),
    [(None, TypeError), ({"success": "0"}, TypeError), ({"success": 1}, NeedChallenge)],
)
async def test_incomplete_sign_responses_are_not_silently_accepted(body, exception, monkeypatch):
    async with GenshinClient(player_id=100000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", AsyncMock(return_value=response(body)))
        with pytest.raises(exception) as error:
            await client.claim_daily_reward(reward=False)
    assert type(error.value) is exception


@pytest.mark.parametrize(
    "body",
    [
        {"is_sign": "false", "total_sign_day": 1},
        {"is_sign": True, "total_sign_day": -1},
        {"is_sign": False, "total_sign_day": True},
    ],
)
async def test_invalid_status_does_not_turn_into_a_signed_day(body, monkeypatch):
    async with GenshinClient(player_id=100000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", AsyncMock(return_value=response(body)))
        with pytest.raises(ValueError, match="Invalid daily"):
            await client.get_reward_info()


@pytest.mark.parametrize(("signed", "count"), [(False, 0), (True, 0), (True, 2)])
async def test_missing_reward_details_do_not_select_an_unrelated_item(signed, count, monkeypatch):
    request = AsyncMock(
        side_effect=[
            response({"success": 0}),
            response({"is_sign": signed, "total_sign_day": count}),
            response({"awards": [{"name": "reward", "cnt": 5, "icon": "reward.png"}]}),
        ]
    )
    async with GenshinClient(player_id=100000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", request)
        assert await client.claim_daily_reward() is None
    assert [c.args[0] for c in request.await_args_list].count("POST") == 1
