from simnet.client.components.auth import AuthClient
from simnet.client.components.chronicle.planet import PlanetBattleChronicleClient
from simnet.client.components.daily import DailyRewardClient
from simnet.client.components.lab import LabClient
from simnet.client.components.planet_market import PlanetMarketClient
from simnet.client.components.self_help.planet import PlanetSelfHelpClient
from simnet.client.components.verify import VerifyClient
from simnet.utils.enums import Game

__all__ = ("PlanetClient",)


class PlanetClient(
    PlanetBattleChronicleClient,
    PlanetMarketClient,
    PlanetSelfHelpClient,
    DailyRewardClient,
    AuthClient,
    LabClient,
    VerifyClient,
):
    """A simple http client for Planet endpoints."""

    game: Game | None = Game.PLANET
