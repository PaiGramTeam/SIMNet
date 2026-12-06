from functools import partial

from simnet.client.components.self_help.base import BaseSelfHelpClient
from simnet.models.planet.self_help import PlanetSelfHelpActionLog
from simnet.utils.enums import Game
from simnet.utils.paginator import WishPaginator


class PlanetSelfHelpClient(BaseSelfHelpClient):
    """Planet self-help component."""

    async def get_planet_action_log(
        self,
        authkey: str,
        limit: int | None = None,
        end_id: int = 0,
        min_id: int = 0,
        *,
        lang: str | None = None,
    ) -> list[PlanetSelfHelpActionLog]:
        """
        Get the action log for a planet user.

        Args:
            authkey: The authkey for the user.
            limit: The number of logs to get.
            end_id: The end ID for the logs.
            min_id: The minimum ID for the logs.
            lang: The language to get the logs in.

        Returns:
            List[PlanetSelfHelpActionLog]: The action logs.
        """
        paginator = WishPaginator(
            end_id,
            min_id,
            partial(
                self.request_self_help,
                endpoint="User/GetActionLog",
                game=Game.PLANET,
                lang=lang,
                params={
                    "authkey": authkey,
                    "size": 100,
                    "page_id": 0,
                },
            ),
        )
        items = await paginator.get(limit)
        return [PlanetSelfHelpActionLog(**i) for i in items]
