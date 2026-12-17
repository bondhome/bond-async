"""Unit tests for Bond API wrapper."""

import pytest
from aiohttp import ClientSession, ClientTimeout

from bond_async import Action, Bond, RequestorUUID
from bond_async.bond_type import BondType

from .action_cases import ACTION_CASES
from .fake_bridge import FakeBridge


@pytest.mark.asyncio
async def test_optional_overrides(bridge: FakeBridge):
    """Tests using external session."""
    async with ClientSession() as session:
        timeout: ClientTimeout = ClientTimeout(total=1)
        bond: Bond = Bond(bridge.host, "test-token", session=session, timeout=timeout)
        bridge.respond("GET", "/v2/sys/version", payload={"some": "version"})
        actual = await bond.version()
        assert actual == {"some": "version"}


@pytest.mark.asyncio
async def test_illegal_requestor_uuid():
    """Tests using illegal requestor UUID."""
    with pytest.raises(ValueError):
        Bond("test-host", "test-token", requestor_uuid=RequestorUUID.TEST)


@pytest.mark.asyncio
async def test_legal_requestor_uuid():
    """Tests using legal requestor UUID."""
    bond = Bond("test-host", "test-token", requestor_uuid=RequestorUUID.ANONYMOUS)
    assert bond._requestor_uuid == RequestorUUID.ANONYMOUS


@pytest.mark.asyncio
async def test_create_message_id():
    bond = Bond("test-host", "test-token", requestor_uuid=RequestorUUID.ANONYMOUS)
    message_id = bond._Bond__create_message_id()
    session_id = bond._session_uuid
    assert message_id[:2] == "ff"
    assert message_id[2:6] == session_id
    assert len(message_id) == 16

    # a new call should generate a new message id, but the requestor uuid and session id should be the same
    new_message_id = bond._Bond__create_message_id()
    assert new_message_id[:2] == "ff"
    assert new_message_id[2:6] == session_id
    assert len(new_message_id) == 16
    assert new_message_id != message_id


@pytest.mark.asyncio
async def test_msg_id_in_request_header(bond: Bond, bridge: FakeBridge):
    """Tests that the token and the message id are in the request headers."""
    bridge.respond("GET", "/v2/sys/version", payload={"some": "version"})
    await bond.version()
    headers = bridge.requests[0].headers
    assert headers["BOND-Token"] == "test-token"
    assert "BOND-UUID" in headers
    msg_id = headers["BOND-UUID"]
    assert msg_id[:2] == "ff"
    assert msg_id[2:6] == bond._session_uuid
    assert len(msg_id) == 16


@pytest.mark.asyncio
async def test_version(bond: Bond, bridge: FakeBridge):
    """Tests version API."""
    bridge.respond("GET", "/v2/sys/version", payload={"some": "version"})
    actual = await bond.version()
    assert actual == {"some": "version"}


@pytest.mark.asyncio
async def test_bond_type(bond: Bond, bridge: FakeBridge):
    """Tests version API."""
    bridge.respond("GET", "/v2/sys/version", payload={"bondid": "KSMJWCE12345"})
    actual = await bond.bond_type()
    assert actual == BondType.SBB_CEILING_FAN


@pytest.mark.asyncio
async def test_bridge(bond: Bond, bridge: FakeBridge):
    """Tests bridge API."""
    bridge.respond("GET", "/v2/bridge", payload={"name": "name", "location": "location"})
    actual = await bond.bridge()
    assert actual == {"name": "name", "location": "location"}


@pytest.mark.asyncio
async def test_token(bond: Bond, bridge: FakeBridge):
    """Tests token API."""
    bridge.respond("GET", "/v2/token", payload={"locked": 0, "token": "8f514567acaf9869"})
    actual = await bond.token()
    assert actual == {"locked": 0, "token": "8f514567acaf9869"}


@pytest.mark.asyncio
async def test_devices(bond: Bond, bridge: FakeBridge):
    """Tests API to get a list of device IDs."""
    bridge.respond(
        "GET",
        "/v2/devices",
        payload={
            "_": "some-hash",
            "__": "some-other-hash",
            "device-1": {"_": "some-hash"},
            "device-2": {"_": "some-hash"},
        },
    )
    actual = await bond.devices()
    assert actual == ["device-1", "device-2"]


@pytest.mark.asyncio
async def test_device(bond: Bond, bridge: FakeBridge):
    """Tests API to get device details."""
    bridge.respond("GET", "/v2/devices/device-1", payload={"some": "device details"})
    actual = await bond.device("device-1")
    assert actual == {"some": "device details"}


@pytest.mark.asyncio
async def test_device_properties(bond: Bond, bridge: FakeBridge):
    """Tests API to get device properties."""
    bridge.respond("GET", "/v2/devices/device-1/properties", payload={"some": "device properties"})
    actual = await bond.device_properties("device-1")
    assert actual == {"some": "device properties"}


@pytest.mark.asyncio
async def test_device_state(bond: Bond, bridge: FakeBridge):
    """Tests API to get device state."""
    bridge.respond("GET", "/v2/devices/device-1/state", payload={"some": "device state"})
    actual = await bond.device_state("device-1")
    assert actual == {"some": "device state"}


@pytest.mark.asyncio
async def test_device_commands(bond: Bond, bridge: FakeBridge):
    """Tests API to get a list of a device's command IDs."""
    bridge.respond(
        "GET",
        "/v2/devices/device-1/commands",
        payload={
            "_": "7fc1e84b",
            "3b20f300": {"_": "9a5e1136"},
            "4ad874d2": {"_": "84819a9f"},
        },
    )
    actual = await bond.device_commands("device-1")
    assert actual == ["3b20f300", "4ad874d2"]


@pytest.mark.asyncio
async def test_device_command_details(bond: Bond, bridge: FakeBridge):
    """Tests API to get a device command's details."""
    command = {"name": "Light", "action": "SetSpeed", "argument": 3, "icon": "speed_3"}
    bridge.respond("GET", "/v2/devices/device-1/commands/3b20f300", payload=command)
    actual = await bond.device_command_details("device-1", "3b20f300")
    assert actual == command


@pytest.mark.asyncio
@pytest.mark.parametrize("action, method, subpath, body", ACTION_CASES)
async def test_action(bond: Bond, bridge: FakeBridge, action: Action, method: str, subpath: str, body: dict):
    """Tests that a device action makes the right request to the API."""
    path = f"/v2/devices/test-device-id/{subpath}"
    bridge.respond(method, path)
    await bond.action("test-device-id", action)
    [request] = bridge.requests
    assert (request.method, request.path, request.json) == (method, path, body)


@pytest.mark.asyncio
async def test_set_bluelight_brightness(bond: Bond, bridge: FakeBridge):
    """Tests set_bluelight_brightness action delegates to API."""
    bridge.respond("PATCH", "/v2/bridge")
    await bond.set_bluelight_brightness(50)
    [request] = bridge.requests
    assert (request.method, request.path, request.json) == ("PATCH", "/v2/bridge", {"bluelight": 50})


@pytest.mark.asyncio
@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
async def test_get_rejects_non_json_constants(bond: Bond, bridge: FakeBridge, constant: str):
    """NaN and Infinity are not JSON; they are refused, as orjson refused them."""
    bridge.respond("GET", "/v2/devices/device-1", body='{"position": %s}' % constant)
    with pytest.raises(ValueError):
        await bond.device("device-1")
