"""Fixtures shared by the bond-async tests."""

import pytest
import pytest_asyncio

from bond_async import Bond

from .fake_bridge import FakeBridge


@pytest_asyncio.fixture
async def bridge():
    """A fake bridge, running for the length of the test."""
    async with FakeBridge() as fake:
        yield fake


@pytest.fixture
def bond(bridge: FakeBridge) -> Bond:
    """A Bond that talks to the fake bridge."""
    return Bond(bridge.host, "test-token")
