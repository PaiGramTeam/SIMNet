"""Offline Enigma of the Labyrinth contracts at the HTTP boundary."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx2
import pytest

from simnet import Region, ZZZClient
from simnet.errors import DataNotPublic

BASE = "https://api-takumi-record.mihoyo.com/event/game_record_zzz/api/zzz/"
MAP = {
    "map_id": 102,
    "map_name": "雅努斯幻境",
    "hard_unlock": True,
    "hell_unlock": True,
    "is_challenge": True,
    "max_rank": 2567,
    "is_show_percent": True,
    "leave_percent": 9125,
    "max_price": "7.12M",
}


def response(data, code=0):
    return SimpleNamespace(is_error=False, json=lambda: {"retcode": code, "data": data})


async def test_progress_and_collection_use_the_selected_player(monkeypatch):
    data = {
        "abyss_unlock": True,
        "season_unlock": True,
        "collect_total_value": "268.4M",
        "big_red_num": "0",
        "millions_evacuations": "75",
        "refresh_time": 5400,
        "abyss_duty": {"cur_duty": 6000, "max_duty": 8000},
        "season_data": {
            "cur_season_id": 4,
            "season_level": 6,
            "season_stage": 5,
            "season_quest": {"cur_quest": 4, "max_quest": 5},
            "season_coin": {"cur_coin": 20400, "max_coin": 18000},
            "refresh_time": 172800,
        },
        "map_list": [MAP],
        "collection_data": {
            "medal_data": {"cur": 0, "total": 1, "list": [{"medal_id": 3, "name": "勋章", "unlock": False}]},
            "goods_data": {
                "cur": 1,
                "total": 8,
                "list": [{"goods_id": 56, "name": "纪念品", "number": 3, "unlock": True}],
            },
        },
        "mining_data": {"unlock": False, "pipeline_list": []},
    }
    transport = AsyncMock(return_value=response(data))
    async with ZZZClient(player_id=10000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", transport)
        info = await client.get_zzz_zenkov_abstract_info(10000002)
    call = transport.await_args
    assert (call.args[0], str(call.args[1])) == ("GET", BASE + "zenkov_abstract_info")
    assert call.kwargs["params"] == {"uid": 10000002, "region": "prod_gf_cn"}
    assert info.collect_total_value == "268.4M"
    assert info.big_red_num == "0"
    assert info.abyss_duty.cur_duty == 6000
    assert info.season_data.season_quest.cur_quest == 4
    assert info.season_data.season_coin.cur_coin == 20400
    assert info.refresh_time == timedelta(minutes=90)
    assert info.collection_data.goods_data.list[0].number == 3
    assert not info.collection_data.medal_data.list[0].unlock
    assert info.map_list[0].max_price == "7.12M"


@pytest.mark.parametrize(
    ("filters", "params"),
    [
        ({}, {}),
        ({"difficulty": 1}, {"difficulty": 1}),
        ({"map_id": 102}, {"map_ids[]": 102}),
        ({"difficulty": 2, "map_id": 102}, {"map_ids[]": 102, "difficulty": 2}),
    ],
)
async def test_recent_runs_are_filtered_by_the_server(filters, params, monkeypatch):
    record = {
        "map_id": 102,
        "map_name": "雅努斯幻境",
        "difficult": "Hell",
        "is_success": True,
        "start_time": {"year": 2026, "month": 12, "day": 28, "hour": 21, "minute": 32, "second": 17},
        "challenge_time": {"year": 0, "month": 0, "day": 0, "hour": 0, "minute": 24, "second": 0},
        "material_total_value": "5600000",
        "avatar_list": [{"id": 1091, "element_type": 202, "rarity": "S", "level": 60, "role_square_url": "agent.png"}],
        "item_list": [{"id": 19, "name": "祖母绿", "price": "236K", "rarity": 5, "icon_url": "gem.png"}],
    }
    transport = AsyncMock(return_value=response({"record_list": [record], "map_list": [MAP]}))
    async with ZZZClient(player_id=10000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", transport)
        result = await client.get_zzz_zenkov_detail(**filters)
    call = transport.await_args
    assert (call.args[0], str(call.args[1])) == ("GET", BASE + "zenkov_detail")
    assert call.kwargs["params"] == {"uid": 10000001, "region": "prod_gf_cn", **params}
    run = result.record_list[0]
    assert run.challenge_time.minute == 24
    assert run.start_time.year == 2026
    assert run.material_total_value == "5600000"
    assert run.avatar_list[0].icon == "agent.png"
    assert run.item_list[0].price == "236K"
    assert result.map_list[0].leave_percent == 9125


async def test_empty_locked_and_private_are_distinct(monkeypatch):
    transport = AsyncMock(
        side_effect=[
            response({"abyss_unlock": False}),
            response({"record_list": []}),
            response(None, 10102),
        ]
    )
    async with ZZZClient(player_id=10000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", transport)
        assert not (await client.get_zzz_zenkov_abstract_info()).abyss_unlock
        assert (await client.get_zzz_zenkov_detail()).record_list == []
        with pytest.raises(DataNotPublic):
            await client.get_zzz_zenkov_detail()


async def test_encoded_map_selection_preserves_other_chronicle_requests(monkeypatch):
    urls = []

    def capture(request):
        urls.append(request.url)
        if request.url.path.endswith("/zenkov_detail"):
            common = {"map_id": 103, "map_name": "黑水基地", "difficult": "Hell", "future_field": "ignored"}
            data = {
                "record_list": [
                    {
                        **common,
                        "is_success": False,
                        "material_total_value": "1024",
                        "challenge_time": {"year": 0, "month": 0, "day": 0, "hour": 1, "minute": 2, "second": 3},
                    },
                    {**common, "is_success": True, "material_total_value": "8.9M"},
                ]
            }
        else:
            data = {"refresh_time": 0, "abyss_collect": [], "unlock": False}
        return httpx2.Response(200, json={"retcode": 0, "data": data})

    async with (
        ZZZClient(player_id=10000001, region=Region.CHINESE) as client,
        httpx2.AsyncClient(transport=httpx2.MockTransport(capture)) as http,
    ):
        monkeypatch.setattr(client.client, "request", http.request)
        detail = await client.get_zzz_zenkov_detail(map_id=103, difficulty=2)
        await client.get_zzz_abyss_abstract()
    assert urls[0].params.get_list("map_ids[]") == ["103"]
    assert urls[0].params["difficulty"] == "2"
    assert [record.material_total_value for record in detail.record_list] == ["1024", "8.9M"]
    assert not detail.record_list[0].is_success
    assert detail.record_list[0].challenge_time.hour == 1
    assert detail.record_list[0].avatar_list == []
    assert dict(urls[1].params) == {
        "role_id": "10000001",
        "server": "prod_gf_cn",
        "uid": "10000001",
        "region": "prod_gf_cn",
    }


@pytest.mark.parametrize("filters", [{"map_id": 0}, {"difficulty": 3}])
async def test_invalid_filters_are_rejected(filters, monkeypatch):
    async with ZZZClient(player_id=10000001, region=Region.CHINESE) as client:
        monkeypatch.setattr(client, "request", AsyncMock())
        with pytest.raises(ValueError, match="Map ID|difficulty"):
            await client.get_zzz_zenkov_detail(**filters)
