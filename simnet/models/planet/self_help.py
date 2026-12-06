from enum import IntEnum

from simnet.models.base import APIModel, DateTimeField, Field


class PlanetSelfHelpActionLogReason(IntEnum):
    """
    Possible reasons for a Planet self-help action log.

    Attributes:
        LOG_OUT: Log out.
        LOG_IN: Log in.
    """

    LOG_OUT = 3
    LOG_IN = 2


class PlanetSelfHelpActionLog(APIModel):
    """
    Planet self-help action log.

    Attributes:
        id: The log ID.
        uid: The user ID.
        time: The time of the log.
        reason: The reason for the log.
        client_ip: The client IP address.
    """

    id: int
    uid: int
    time: DateTimeField
    reason: PlanetSelfHelpActionLogReason = Field(alias="action_id")
    client_ip: str | None = ""

    @property
    def status(self) -> int:
        return 1 if self.reason == PlanetSelfHelpActionLogReason.LOG_IN else 0
