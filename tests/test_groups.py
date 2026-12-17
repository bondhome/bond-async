"""Unit tests for Bond API wrapper."""

import pytest

from bond_async import Action, Bond

from .action_cases import ACTION_CASES
from .fake_bridge import FakeBridge

ROOT_WITHOUT_GROUPS = {
    "_": "b7e976b1",
    "__": "00000000",
    "devices": {"_": "0b64ba79"},
    "signal": {"_": "00000000"},
    "sys": {"_": "89858d62"},
    "api": {"_": "d00c7b8f"},
    "bridge": {"_": "df239de9"},
    "token": {"_": "aa72441a"},
}


@pytest.mark.asyncio
async def test_groups_supported(bond: Bond, bridge: FakeBridge):
    """Tests checking if Bond supports groups."""
    bridge.respond("GET", "/v2/", payload={**ROOT_WITHOUT_GROUPS, "groups": {"_": "71ce683b"}})
    actual = await bond.supports_groups()
    assert actual is True


@pytest.mark.asyncio
async def test_groups_unsupported(bond: Bond, bridge: FakeBridge):
    """Tests checking if Bond supports groups."""
    bridge.respond("GET", "/v2/", payload=ROOT_WITHOUT_GROUPS)
    actual = await bond.supports_groups()
    assert actual is False


@pytest.mark.asyncio
async def test_groups(bond: Bond, bridge: FakeBridge):
    """Tests API to get a list of group IDs."""
    bridge.respond(
        "GET",
        "/v2/groups",
        payload={
            "_": "some-hash",
            "__": "some-other-hash",
            "group-1": {"_": "some-hash"},
            "group-2": {"_": "some-hash"},
        },
    )
    actual = await bond.groups()
    assert actual == ["group-1", "group-2"]


@pytest.mark.asyncio
async def test_group(bond: Bond, bridge: FakeBridge):
    """Tests API to get group details."""
    bridge.respond("GET", "/v2/groups/group-1", payload={"some": "group details"})
    actual = await bond.group("group-1")
    assert actual == {"some": "group details"}


@pytest.mark.asyncio
async def test_group_properties(bond: Bond, bridge: FakeBridge):
    """Tests API to get group properties."""
    bridge.respond("GET", "/v2/groups/group-1/properties", payload={"some": "group properties"})
    actual = await bond.group_properties("group-1")
    assert actual == {"some": "group properties"}


@pytest.mark.asyncio
async def test_group_state(bond: Bond, bridge: FakeBridge):
    """Tests API to get group state."""
    bridge.respond("GET", "/v2/groups/group-1/state", payload={"some": "group state"})
    actual = await bond.group_state("group-1")
    assert actual == {"some": "group state"}


@pytest.mark.asyncio
@pytest.mark.parametrize("action, method, subpath, body", ACTION_CASES)
async def test_group_action(bond: Bond, bridge: FakeBridge, action: Action, method: str, subpath: str, body: dict):
    """Tests that a group action makes the right request to the API."""
    path = f"/v2/groups/test-group-id/{subpath}"
    bridge.respond(method, path)
    await bond.group_action("test-group-id", action)
    [request] = bridge.requests
    assert (request.method, request.path, request.json) == (method, path, body)
