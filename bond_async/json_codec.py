"""JSON parsing for data from the Bond.

The standard library's json module accepts NaN, Infinity and -Infinity,
which are not JSON (RFC 8259) and which the Bond never sends. They are
rejected here, as orjson rejected them before bond_async moved to json.
"""

import json
from typing import Any, NoReturn, Union


def _reject_constant(name: str) -> NoReturn:
    raise ValueError(f"{name} is not valid JSON")


def loads(data: Union[str, bytes, bytearray]) -> Any:
    """Parse JSON text, refusing NaN, Infinity and -Infinity with ValueError."""
    return json.loads(data, parse_constant=_reject_constant)
