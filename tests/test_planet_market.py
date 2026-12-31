"""Starmigo Market contracts exercised with an offline HTTP transport."""

from contextlib import asynccontextmanager

import httpx2
import pytest
from pydantic import ValidationError

from simnet import PlanetClient, Region
from simnet.errors import DataNotPublic
from simnet.models.planet.market import PlanetGoodsKind


@asynccontextmanager
async def market(monkeypatch, replies, *, uid=100000001, region=Region.CHINESE):
    requests = []

    def serve(request):
        requests.append(request)
        return httpx2.Response(200, json=replies.pop(0))

    async with (
        PlanetClient(player_id=uid, region=region, lang="zh-cn") as client,
        httpx2.AsyncClient(transport=httpx2.MockTransport(serve)) as http,
    ):
        monkeypatch.setattr(client.client, "request", http.request)
        yield client, requests


@pytest.mark.parametrize(
    ("uid", "region", "host", "biz", "server", "lang"),
    [
        (100000001, Region.CHINESE, "api-takumi.mihoyo.com", "hyg_cn", "prod_gf_cn", "zh-cn"),
        (800000001, Region.OVERSEAS, "sg-act-public-api.hoyoverse.com", "hyg_global", "prod_official_asia", "en-us"),
    ],
)
async def test_market_home_and_fallback_prices(monkeypatch, uid, region, host, biz, server, lang):
    home = {
        "player": {"uid": str(uid)},
        "crops": [{"item_id": "1", "name": "Turnip", "price": 15}],
        "goods": [{"item_id": 4, "name": "Blue{NON_BREAK_SPACE}Jacket", "category_l1": 5}],
        "seeds": [{"item_id": 3, "name": "Pea"}],
        "goods_countdown": {"remain_seconds": 320, "refresh_end_time": "1800000000"},
        "visit_code": {"available": True, "code": "ABCDEFGH"},
    }
    fallback = {
        "crop_price_from_muip": True,
        "crops": [{"item_id": 1, "name": "Turnip", "price_multiplier": 80}],
        "goods": None,
    }
    async with market(monkeypatch, [{"data": home}, {"data": fallback}], uid=uid, region=region) as (client, requests):
        result = await client.get_planet_market_home(lang=lang)
        pending = await client.get_planet_market_home()
    assert requests[0].method == "GET"
    assert requests[0].url.host == host
    assert requests[0].url.path == "/event/hyg_wet_market/shop/home"
    assert dict(requests[0].url.params) == {"uid": str(uid), "region": server, "game_biz": biz, "lang": lang}
    assert result.player.uid == uid
    assert result.crops[0].price == 15
    assert result.goods[0].name == "Blue Jacket"
    assert result.goods_countdown.remain_seconds == 320
    assert result.visit_code.available
    assert result.seeds[0].item_id == 3
    assert not pending.goods
    assert pending.crop_price_from_muip
    assert pending.crops[0].price is None
    assert pending.crops[0].price_multiplier == 80


@pytest.mark.parametrize(("kind", "category"), [(PlanetGoodsKind.CLOTHING, 5), (PlanetGoodsKind.FURNITURE, 4)])
async def test_lookup_and_shop_board_keep_category_item_and_period(monkeypatch, kind, category):
    replies = [
        {"data": {"categories": [{"id": category, "children": [{"id": 19, "name": "Winter"}]}]}},
        {"data": {"items": [{"id": "170", "value": "蓝色冲锋衣"}], "offset": 12, "has_more": True}},
        {
            "data": {
                "entries": [
                    {"item": {"item_id": 170, "price": 300}, "visit_code": "AB12CD34"},
                    {"item": {"item_id": 170}, "visit_code": "OLD", "stale_period": True},
                    {"item": {"item_id": 170}, "visit_code": None},
                ]
            }
        },
    ]
    async with market(monkeypatch, replies) as (client, requests):
        tree = await client.get_planet_goods_categories()
        options = await client.get_planet_market_options(kind, "蓝色", category_l2=19, offset=10, limit=2)
        board = await client.get_planet_goods_list(kind, options.items[0].id)
    assert [r.url.path for r in requests] == [
        "/event/hyg_wet_market/goods/categories",
        "/event/hyg_wet_market/market/filter_options",
        "/event/hyg_wet_market/goods/list",
    ]
    assert tree.categories[0].children[0].name == "Winter"
    assert options.has_more
    assert options.offset == 12
    assert options.items[0].value == "蓝色冲锋衣"
    common = dict(requests[0].url.params)
    assert dict(requests[1].url.params) == {
        **common,
        "dict_type": kind.value,
        "value": "蓝色",
        "type": "19",
        "offset": "10",
        "limit": "2",
    }
    assert dict(requests[2].url.params) == {
        **common,
        "category_l1": str(category),
        "category_l2": "0",
        "filter_item_id": "170",
    }
    current, expired, private = board.entries
    assert current.item.price == 300
    assert current.visit_code == "AB12CD34"
    assert not current.stale_period
    assert expired.stale_period
    assert private.visit_code is None


async def test_empty_malformed_and_private_boards_are_distinct(monkeypatch):
    replies = [{"data": {"entries": []}}, {"data": {"entries": "invalid"}}, {"retcode": 10102, "data": None}]
    async with market(monkeypatch, replies) as (client, _):
        assert not (await client.get_planet_goods_list(PlanetGoodsKind.CLOTHING)).entries
        with pytest.raises(ValidationError):
            await client.get_planet_goods_list(PlanetGoodsKind.CLOTHING)
        with pytest.raises(DataNotPublic):
            await client.get_planet_market_home()


async def test_wrong_region_does_not_send_a_market_request(monkeypatch):
    async with market(monkeypatch, [], uid=800000001) as (client, requests):
        with pytest.raises(ValueError, match="region"):
            await client.get_planet_market_home()
    assert not requests
