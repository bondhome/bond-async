"""Unit tests for Bond BPUP."""

from unittest.mock import call, MagicMock, patch
from typing import Optional
import asyncio
import pytest
import datetime as dt

from . import mock_time_changed
from bond_async.bpup import BPUPSubscriptions, BPUProtocol, start_bpup

MOCK_ADDR = ("127.0.0.1", 1)


def mock_protocol_connection_lost(
    protocol: asyncio.BaseProtocol, exc: Optional[Exception]
) -> None:
    """Mock an asyncio.Protocol connection lost callback."""
    protocol.connection_lost(exc)
    protocol.transport.is_closing = MagicMock(return_value=True)


@pytest.fixture(name="transport")
def transport_fixture():
    """Creates transport fixture."""
    transport = MagicMock(auto_spec=asyncio.DatagramTransport)
    transport.is_closing = MagicMock(return_value=False)

    def _mock_close(*_):
        transport.is_closing = MagicMock(return_value=True)

    transport.close = _mock_close
    return transport


@pytest.mark.asyncio
async def test_protocol_keep_alive_close(transport):
    bpup_subscriptions = BPUPSubscriptions()
    loop = asyncio.get_event_loop()
    bpup_protocol = BPUProtocol(bpup_subscriptions)

    bpup_protocol.connection_made(transport)
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()

    mock_time_changed(loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=60))
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()

    bpup_protocol.stop()

    mock_time_changed(
        loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=120)
    )
    assert transport.sendto.mock_calls == []


@pytest.mark.asyncio
async def test_protocol_keep_connection_lost_no_error(transport, caplog):
    bpup_subscriptions = BPUPSubscriptions()
    loop = asyncio.get_event_loop()
    bpup_protocol = BPUProtocol(bpup_subscriptions)

    bpup_protocol.connection_made(transport)
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()
    assert bpup_subscriptions.alive is False
    bpup_protocol.datagram_received(
        b'{"B":"KNKSADE42149","d":0,"v":"v2.29.2-beta"}\n', MOCK_ADDR
    )
    assert bpup_subscriptions.alive is True

    mock_time_changed(loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=60))
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()

    mock_protocol_connection_lost(bpup_protocol, None)
    assert "BPUP connection lost" not in caplog.text
    assert bpup_subscriptions.alive is False

    mock_time_changed(
        loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=120)
    )
    assert transport.sendto.mock_calls == []


@pytest.mark.asyncio
async def test_protocol_keep_connection_lost_with_error(transport, caplog):
    bpup_subscriptions = BPUPSubscriptions()
    loop = asyncio.get_event_loop()
    bpup_protocol = BPUProtocol(bpup_subscriptions)

    bpup_protocol.connection_made(transport)
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()
    assert bpup_subscriptions.alive is False
    bpup_protocol.datagram_received(
        b'{"B":"KNKSADE42149","d":0,"v":"v2.29.2-beta"}\n', MOCK_ADDR
    )

    mock_time_changed(loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=60))
    assert transport.sendto.mock_calls == [call(b"\n")]
    transport.sendto.reset_mock()
    assert bpup_subscriptions.alive is True

    mock_protocol_connection_lost(bpup_protocol, OSError())

    assert "BPUP connection lost" in caplog.text
    assert bpup_subscriptions.alive is False

    assert transport.sendto.mock_calls == []
    mock_time_changed(
        loop, dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=120)
    )
    assert transport.sendto.mock_calls == []


@pytest.mark.asyncio
async def test_protocol_subscriptions(transport, caplog):
    bpup_subscriptions = BPUPSubscriptions()
    bpup_protocol = BPUProtocol(bpup_subscriptions)
    last_msg = None

    def _on_new_message(msg):
        nonlocal last_msg
        last_msg = msg

    bpup_subscriptions.subscribe("1", _on_new_message)

    bpup_protocol.connection_made(transport)
    # Make sure we can do it again
    bpup_protocol.connection_made(transport)
    bpup_protocol.datagram_received(
        b'{"B":"KNKSADE42149","d":0,"v":"v2.29.2-beta"}\n', MOCK_ADDR
    )

    bpup_protocol.datagram_received(
        b'{"t":"devices/1/state","s":200,"b":{"power":1,"speed":1,"timer":0,"breeze":[0,50,50],"_":"690b6aff"}}\n',
        MOCK_ADDR,
    )

    assert last_msg == {
        "t": "devices/1/state",
        "s": 200,
        "b": {
            "power": 1,
            "speed": 1,
            "timer": 0,
            "breeze": [0, 50, 50],
            "_": "690b6aff",
        },
    }

    bpup_protocol.datagram_received(
        b'{"t":"devices/1/state","s":200,"b":{"power":1,"speed":1,"timer":0,"breeze":[0,50,50],"_":"690b6aff"}}\n',
        MOCK_ADDR,
    )
    # 500 error should not trigger a new message
    assert last_msg == {
        "t": "devices/1/state",
        "s": 200,
        "b": {
            "power": 1,
            "speed": 1,
            "timer": 0,
            "breeze": [0, 50, 50],
            "_": "690b6aff",
        },
    }

    last_msg = {}
    bpup_subscriptions.unsubscribe("1", _on_new_message)
    bpup_protocol.datagram_received(
        b'{"t":"devices/1/state","s":200,"b":{"power":1,"speed":1,"timer":0,"breeze":[0,50,50],"_":"690b6aff"}}\n',
        MOCK_ADDR,
    )
    assert last_msg == {}

    bpup_protocol.datagram_received(
        b'{"B":"KVPRBDGXXXXX","_error_id":633,"_error_msg":"BPUP client timeout"}',
        MOCK_ADDR,
    )
    assert last_msg == {}

    bpup_protocol.datagram_received(
        b"GIGO",
        MOCK_ADDR,
    )
    assert "Failed to process BPUP message" in caplog.text
    assert "GIGO" in caplog.text


@pytest.mark.asyncio
async def test_protocol_errors(transport, caplog):
    bpup_subscriptions = BPUPSubscriptions()
    bpup_protocol = BPUProtocol(bpup_subscriptions)
    bpup_protocol.connection_made(transport)
    bpup_protocol.error_received(OSError())
    assert "BPUP error" in caplog.text


@pytest.mark.asyncio
async def test_start_bpup(transport):
    loop = asyncio.get_event_loop()
    bpup_subscriptions = BPUPSubscriptions()

    async def _mock_create_datagram_endpoint(func, remote_addr=None):
        return transport, func()

    with patch.object(loop, "create_datagram_endpoint", _mock_create_datagram_endpoint):
        stop = await start_bpup("127.0.0.1", bpup_subscriptions)

    stop()


@pytest.mark.parametrize(
    "datagram",
    [
        # More digits than sys.get_int_max_str_digits() (4300 by default): ValueError.
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"x":' + b"9" * 5000 + b"}}",
        # Invalid UTF-8: UnicodeDecodeError, a ValueError.
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"x":"\xff"}}',
        # Not JSON, and rejected as orjson rejected them.
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"position":NaN}}',
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"position":Infinity}}',
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"position":-Infinity}}',
    ],
    ids=["too-many-digits", "invalid-utf8", "nan", "infinity", "minus-infinity"],
)
@pytest.mark.asyncio
async def test_protocol_rejected_datagram_is_logged_not_raised(transport, caplog, datagram):
    bpup_subscriptions = BPUPSubscriptions()
    callback = MagicMock()
    bpup_subscriptions.subscribe("1", callback)
    bpup_protocol = BPUProtocol(bpup_subscriptions)
    bpup_protocol.connection_made(transport)

    bpup_protocol.datagram_received(datagram, MOCK_ADDR)

    assert "Failed to process BPUP message" in caplog.text
    callback.assert_not_called()


@pytest.mark.asyncio
async def test_protocol_deeply_nested_datagram_is_logged_not_raised(transport, caplog):
    # How deep json must nest before RecursionError depends on the Python version
    # (from about 2,000 on 3.9-3.11 to none at 32,000 on 3.14), so the parser is
    # made to raise it here.
    bpup_subscriptions = BPUPSubscriptions()
    bpup_protocol = BPUProtocol(bpup_subscriptions)
    bpup_protocol.connection_made(transport)

    with patch("bond_async.bpup.loads", side_effect=RecursionError("too deep")):
        bpup_protocol.datagram_received(b"[" * 100 + b"]" * 100, MOCK_ADDR)

    assert "Failed to process BPUP message" in caplog.text


@pytest.mark.asyncio
async def test_protocol_valid_datagram_reaches_subscriber(transport):
    # The control for the rejected datagrams above: the same message with a valid value is delivered.
    bpup_subscriptions = BPUPSubscriptions()
    callback = MagicMock()
    bpup_subscriptions.subscribe("1", callback)
    bpup_protocol = BPUProtocol(bpup_subscriptions)
    bpup_protocol.connection_made(transport)

    bpup_protocol.datagram_received(
        b'{"B":"KNKSADE42149","t":"devices/1/state","s":200,"b":{"position":' + b"9" * 4300 + b"}}\n",
        MOCK_ADDR,
    )

    callback.assert_called_once()
    assert callback.call_args[0][0]["b"]["position"] == int("9" * 4300)
