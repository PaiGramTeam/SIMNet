import httpx2
import pytest

from simnet import EnkaClient
from simnet.errors import (
    EnkaError,
    EnkaInvalidResponse,
    EnkaInvalidUID,
    EnkaMaintenance,
    EnkaPlayerNotFound,
    EnkaProfileUnavailable,
    EnkaRateLimited,
    EnkaUnavailable,
    EnkaUpstreamBusy,
    EnkaUpstreamError,
    EnkaUpstreamTimeout,
    NetworkError,
    TimedOut,
)

UID = 800000001
SHOWCASE = {"uid": str(UID), "ttl": 90, "playerInfo": {"nickname": "Player"}}


async def test_public_requests_do_not_replay_cookies_or_send_account_headers():
    requests = []

    def respond(request):
        requests.append(request)
        return httpx2.Response(
            200,
            headers={"Set-Cookie": "session=example; Path=/"},
            json={**SHOWCASE, "uid": request.url.path.split("/")[-2]},
        )

    async with EnkaClient(transport=httpx2.MockTransport(respond), user_agent="Example/1.0") as client:
        first = await client.get_genshin_showcase(UID)
        second = await client.get_genshin_showcase("1800000001")
    assert (first.uid, first.ttl, first.player.nickname, first.characters) == (UID, 90, "Player", [])
    assert second.uid == 1800000001
    assert [str(r.url) for r in requests] == [
        "https://enka.network/api/uid/800000001/",
        "https://enka.network/api/uid/1800000001/",
    ]
    for request in requests:
        assert request.method == "GET"
        assert request.headers["user-agent"] == "Example/1.0"
        assert request.headers["accept"] == "application/json"
        assert not {"authorization", "cookie", "ds"}.intersection(request.headers)
        assert not any(key.startswith("x-rpc-") for key in request.headers)


async def test_profile_placeholders_do_not_hide_detailed_characters():
    def respond(request):
        assert "SIMNet" in request.headers["user-agent"]
        return httpx2.Response(
            200,
            json={
                "uid": UID,
                "ttl": 0,
                "profileUnavailable": True,
                "playerInfo": {"nickname": "???", "level": 1},
                "avatarInfoList": [
                    {
                        "avatarId": 10000037,
                        "propMap": {"4001": {"ival": "70"}},
                        "skillLevelMap": {"10371": 4, "10372": 6, "10373": 5},
                        "fightPropMap": {"2000": 18000},
                        "equipList": [{"itemId": 15401, "weapon": {"level": 70, "promoteLevel": 5}}],
                    }
                ],
            },
        )

    async with EnkaClient(transport=httpx2.MockTransport(respond)) as client:
        showcase = await client.get_genshin_showcase(UID)
    assert showcase.profile_unavailable
    assert showcase.ttl == 0
    assert showcase.characters[0].id == 10000037
    assert showcase.characters[0].weapon.level == 70


async def test_profile_previews_do_not_imply_public_builds():
    player = {"nickname": "Player", "showAvatarInfoList": [{"avatarId": 10000007, "level": 90}]}
    transport = httpx2.MockTransport(lambda _: httpx2.Response(200, json={**SHOWCASE, "playerInfo": player}))
    async with EnkaClient(transport=transport) as client:
        result = await client.get_genshin_showcase(UID)
    assert result.player.previews[0].id == 10000007
    assert result.characters == []


@pytest.mark.parametrize(
    "uid", [True, 1, 0, -UID, 400000001, 1234567890, 800000001.0, "0800000001", "８０００００００１", "800000001/?info"]
)
async def test_invalid_uid_rejected_before_network_access(uid):
    def unexpected(request):
        pytest.fail("Invalid UIDs must not reach Enka")

    async with EnkaClient(transport=httpx2.MockTransport(unexpected)) as client:
        with pytest.raises(EnkaInvalidUID) as error:
            await client.get_genshin_showcase(uid)
    assert error.value.status_code is None


@pytest.mark.parametrize("agent", ["", "  ", "example\r\nCookie: test"])
def test_invalid_user_agent(agent):
    with pytest.raises(ValueError, match="User-Agent"):
        EnkaClient(user_agent=agent)


@pytest.mark.parametrize(
    ("status", "code", "exception", "expected_code"),
    [
        (400, "wrong_uid", EnkaInvalidUID, "wrong_uid"),
        (404, "not_found", EnkaPlayerNotFound, "not_found"),
        (404, "profile_unavailable", EnkaProfileUnavailable, "profile_unavailable"),
        (404, "unexpected", EnkaError, "unexpected_status"),
        (404, None, EnkaError, "unexpected_status"),
        (424, "maintenance", EnkaMaintenance, "maintenance"),
        (429, "upstream_busy", EnkaUpstreamBusy, "upstream_busy"),
        (429, None, EnkaRateLimited, "rate_limited"),
        (429, ["invalid"], EnkaRateLimited, "rate_limited"),
        (500, "upstream_fail", EnkaUpstreamError, "upstream_fail"),
        (503, None, EnkaUnavailable, "unavailable"),
        (504, "upstream_timeout", EnkaUpstreamTimeout, "upstream_timeout"),
        (403, "not_found", EnkaError, "unexpected_status"),
        (302, None, EnkaError, "unexpected_status"),
    ],
)
async def test_enka_errors_use_status_and_safe_codes_without_retries(status, code, exception, expected_code):
    requests = []

    def respond(request):
        requests.append(request)
        if code is None:
            return httpx2.Response(status, text="internal diagnostic", headers={"Location": "https://example.org/"})
        return httpx2.Response(status, json={"code": code, "message": "internal diagnostic"})

    async with EnkaClient(transport=httpx2.MockTransport(respond)) as client:
        with pytest.raises(exception) as error:
            await client.get_genshin_showcase(UID)
    assert type(error.value) is exception
    assert error.value.status_code == status
    assert error.value.code == expected_code
    assert "internal diagnostic" not in str(error.value)
    assert len(requests) == 1


@pytest.mark.parametrize(
    "changes",
    [
        None,
        {"uid": UID + 1},
        {"uid": 800000001.0},
        {"ttl": -1},
        {"ttl": False},
        {"playerInfo": {}},
        {"avatarInfoList": "invalid"},
        {"avatarInfoList": [{"avatarId": 10000037, "propMap": {}, "fightPropMap": {}}]},
    ],
)
async def test_invalid_success_responses_are_never_returned_as_empty_showcases(changes):
    def respond(request):
        if changes is None:
            return httpx2.Response(200, text="<html>internal diagnostic</html>")
        return httpx2.Response(200, json={**SHOWCASE, **changes, "sensitive": "internal diagnostic"})

    async with EnkaClient(transport=httpx2.MockTransport(respond)) as client:
        with pytest.raises(EnkaInvalidResponse) as error:
            await client.get_genshin_showcase(UID)
    assert error.value.status_code == 200
    assert "internal diagnostic" not in str(error.value)


@pytest.mark.parametrize(("failure", "expected"), [(httpx2.ReadTimeout, TimedOut), (httpx2.ConnectError, NetworkError)])
async def test_transport_failures_preserve_the_exception_chain(failure, expected):
    def respond(request):
        raise failure("internal diagnostic", request=request)

    async with EnkaClient(transport=httpx2.MockTransport(respond)) as client:
        with pytest.raises(expected) as error:
            await client.get_genshin_showcase(UID)
    assert type(error.value) is expected
    assert isinstance(error.value.__cause__, failure)
    assert "internal diagnostic" not in str(error.value)
