"""Unit tests for the signal scan and transmit API."""

import asyncio

import pytest

from bond_async import Bond

from .fake_bridge import FakeBridge

SIGNAL = {
    "freq": 433920,
    "bps": 40000,
    "deviation": 0,
    "reps": 1,
    "modulation": "OOK",
    "encoding": "hex",
    "data": "a5a5ff00",
}
RUNNING = {"running": True, "success": False, "progress": 40, "freq": 433920, "modulation": "OOK"}
FOUND = {"running": False, "success": True, "progress": 100, "freq": 433920, "modulation": "OOK"}
NOT_FOUND = {"running": False, "success": False, "progress": 100, "freq": 433920, "modulation": "OOK"}


def requests_made(bridge: FakeBridge) -> list:
    return [(request.method, request.path, request.json) for request in bridge.requests]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs, body",
    [
        ({}, {}),
        ({"freq": 433920}, {"freq": 433920}),
        ({"freq": 38}, {"freq": 38}),
        ({"freq": 868000, "modulation": "GFSK", "deviation": 20}, {"freq": 868000, "modulation": "GFSK", "deviation": 20}),
    ],
)
async def test_signal_scan_start(bond: Bond, bridge: FakeBridge, kwargs: dict, body: dict):
    """Tests that a scan sends only the fields given."""
    bridge.respond("PUT", "/v2/signal/scan", payload=RUNNING)
    await bond.signal_scan_start(**kwargs)
    assert requests_made(bridge) == [("PUT", "/v2/signal/scan", body)]


@pytest.mark.asyncio
async def test_signal_scan_status(bond: Bond, bridge: FakeBridge):
    """Tests API to get the scan's progress."""
    bridge.respond("GET", "/v2/signal/scan", payload=RUNNING)
    assert await bond.signal_scan_status() == RUNNING


@pytest.mark.asyncio
async def test_signal_scan_stop(bond: Bond, bridge: FakeBridge):
    """Tests API to stop a scan."""
    bridge.respond("DELETE", "/v2/signal/scan", payload=NOT_FOUND)
    await bond.signal_scan_stop()
    assert requests_made(bridge) == [("DELETE", "/v2/signal/scan", None)]


@pytest.mark.asyncio
async def test_signal_scan_result(bond: Bond, bridge: FakeBridge):
    """Tests API to get the signal a scan found."""
    bridge.respond("GET", "/v2/signal/scan/signal", payload=SIGNAL)
    assert await bond.signal_scan_result() == SIGNAL


@pytest.mark.asyncio
async def test_signal_scan_result_none(bond: Bond, bridge: FakeBridge):
    """The Bridge answers 204, no content, while it has no signal."""
    bridge.respond("GET", "/v2/signal/scan/signal", status=204)
    assert await bond.signal_scan_result() is None


@pytest.mark.asyncio
async def test_scan_for_signal_found(bond: Bond, bridge: FakeBridge):
    """Tests that scan_for_signal polls until the scan ends, then returns the signal."""
    bridge.respond("PUT", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("GET", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("GET", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("GET", "/v2/signal/scan", payload=FOUND)
    bridge.respond("GET", "/v2/signal/scan/signal", payload=SIGNAL)

    assert await bond.scan_for_signal(433920, poll_interval=0) == SIGNAL
    assert [(method, path) for method, path, _ in requests_made(bridge)] == [
        ("PUT", "/v2/signal/scan"),
        ("GET", "/v2/signal/scan"),
        ("GET", "/v2/signal/scan"),
        ("GET", "/v2/signal/scan"),
        ("GET", "/v2/signal/scan/signal"),
    ]


@pytest.mark.asyncio
async def test_scan_for_signal_not_found(bond: Bond, bridge: FakeBridge):
    """A scan that ends without a signal returns None, without asking for one."""
    bridge.respond("PUT", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("GET", "/v2/signal/scan", payload=NOT_FOUND)

    assert await bond.scan_for_signal(poll_interval=0) is None
    assert ("GET", "/v2/signal/scan/signal", None) not in requests_made(bridge)


@pytest.mark.asyncio
async def test_scan_for_signal_cancelled_stops_scan(bond: Bond, bridge: FakeBridge):
    """A caller that gives up leaves no scan running on the Bridge."""
    bridge.respond("PUT", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("GET", "/v2/signal/scan", payload=RUNNING)
    bridge.respond("DELETE", "/v2/signal/scan", payload=NOT_FOUND)

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(bond.scan_for_signal(poll_interval=0.01), timeout=0.1)
    assert requests_made(bridge)[-1] == ("DELETE", "/v2/signal/scan", None)


@pytest.mark.asyncio
async def test_signal_transmit(bond: Bond, bridge: FakeBridge):
    """Tests that a transmission sends the required fields, reps defaulting to 1, and no others."""
    bridge.respond("PUT", "/v2/signal/tx", status=204)
    await bond.signal_transmit(freq=433920, data="110100110110H", bps=1000)
    assert requests_made(bridge) == [
        ("PUT", "/v2/signal/tx", {"freq": 433920, "data": "110100110110H", "bps": 1000, "reps": 1})
    ]


@pytest.mark.asyncio
async def test_signal_transmit_scan_result(bond: Bond, bridge: FakeBridge):
    """A signal from signal_scan_result can be sent back as keyword arguments."""
    bridge.respond("PUT", "/v2/signal/tx", status=204)
    await bond.signal_transmit(**SIGNAL)
    assert requests_made(bridge) == [("PUT", "/v2/signal/tx", SIGNAL)]


@pytest.mark.asyncio
async def test_signal_transmit_scanned(bond: Bond, bridge: FakeBridge):
    """Tests API to transmit the signal the last scan found."""
    bridge.respond("PUT", "/v2/signal/tx", status=204)
    await bond.signal_transmit_scanned()
    assert requests_made(bridge) == [("PUT", "/v2/signal/tx", {"use_scan": True})]


@pytest.mark.asyncio
async def test_signal_transmit_cancel(bond: Bond, bridge: FakeBridge):
    """Tests API to cancel a transmission."""
    bridge.respond("DELETE", "/v2/signal/tx", status=204)
    await bond.signal_transmit_cancel()
    assert requests_made(bridge) == [("DELETE", "/v2/signal/tx", None)]
