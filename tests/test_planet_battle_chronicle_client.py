from typing import TYPE_CHECKING, Optional

import pytest
import pytest_asyncio

from simnet.client.components.chronicle.planet import PlanetBattleChronicleClient

if TYPE_CHECKING:
    from simnet.client.cookies import Cookies
    from simnet.utils.enums import Region


@pytest_asyncio.fixture
async def planet_client(
    planet_player_id: int, region: "Region", cookies: "Cookies", planet_cookies: Optional["Cookies"]
):
    if planet_player_id is None:
        pytest.skip("Test case test_planet_battle_chronicle_client skipped: No planet player id set.")
    async with PlanetBattleChronicleClient(
        player_id=planet_player_id,
        cookies=planet_cookies or cookies,
        region=region,
    ) as client_instance:
        yield client_instance


@pytest.mark.asyncio
class TestPlanetBattleChronicleClient:
    @staticmethod
    async def test_get_planet_user(planet_client: "PlanetBattleChronicleClient"):
        user_info = await planet_client.get_planet_user()
        assert user_info is not None
