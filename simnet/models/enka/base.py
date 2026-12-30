import re
from typing import Annotated

from pydantic import BeforeValidator, ConfigDict, Field, StrictInt

from simnet.models.base import APIModel


def _parse_integer(value: object) -> object:
    """Accept decimal strings in snapshots without coercing booleans or floats to integers."""
    if isinstance(value, str) and re.fullmatch(r"-?[0-9]+", value):
        return int(value)
    return value


Integer = Annotated[StrictInt, BeforeValidator(_parse_integer)]
PositiveInt = Annotated[Integer, Field(gt=0)]
NonNegativeInt = Annotated[Integer, Field(ge=0)]


class EnkaModel(APIModel):
    """Keep unrecognized fields when saving and reloading showcase snapshots."""

    model_config = ConfigDict(extra="allow", populate_by_name=True, hide_input_in_errors=True, allow_inf_nan=False)
