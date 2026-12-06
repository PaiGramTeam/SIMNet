from typing import TYPE_CHECKING, Optional

import pytest
import pytest_asyncio

from simnet.client.planet import PlanetClient
from simnet.utils.enums import Game

if TYPE_CHECKING:
    from simnet.client.cookies import Cookies
    from simnet.utils.enums import Region


@pytest_asyncio.fixture
async def planet_client(
    planet_player_id: int, region: "Region", cookies: "Cookies", planet_cookies: Optional["Cookies"]
):
    if planet_player_id is None:
        pytest.skip("Test case test_planet skipped: No planet player id set.")
    async with PlanetClient(
        player_id=planet_player_id,
        cookies=planet_cookies or cookies,
        region=region,
    ) as client_instance:
        yield client_instance


@pytest.mark.asyncio
class TestPlanetClient:
    @staticmethod
    async def test_game(planet_client: "PlanetClient"):
        assert planet_client.game == Game.PLANET
