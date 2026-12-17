"""A fake Bond bridge for the HTTP client tests."""

import asyncio
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from aiohttp import web
from aiohttp.test_utils import RawTestServer
from multidict import CIMultiDict


@dataclass
class RecordedRequest:
    """A request the fake bridge received."""

    method: str
    path: str
    headers: CIMultiDict
    json: Any


@dataclass
class _Response:
    status: int
    body: Optional[str]
    delay: float


class FakeBridge:
    """A Bond bridge served on localhost by aiohttp's own test server.

    The tests talk to it over a real socket, through aiohttp's real client
    and response parser, so they need no mocking library that patches
    aiohttp internals. A test registers a response with respond(), points a
    Bond at host, and checks what the bridge received in requests. A
    request with no registered response gets 404. Responses registered
    for the same method and path are given in turn, and the last one
    again for every request after it.
    """

    def __init__(self) -> None:
        self.requests: List[RecordedRequest] = []
        self._responses: Dict[Tuple[str, str], List[_Response]] = {}
        self._server = RawTestServer(self._handle)

    async def __aenter__(self) -> "FakeBridge":
        await self._server.start_server()
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self._server.close()

    @property
    def host(self) -> str:
        """The host:port to give Bond."""
        return f"{self._server.host}:{self._server.port}"

    def respond(
            self,
            method: str,
            path: str,
            *,
            payload: Any = None,
            body: Optional[str] = None,
            status: int = 200,
            delay: float = 0,
    ) -> None:
        """Queue an answer to method on path: payload encoded as JSON, or body as given.

        With delay, wait that many seconds before answering.
        """
        if payload is not None:
            body = json.dumps(payload)
        self._responses.setdefault((method.upper(), path), []).append(_Response(status, body, delay))

    async def _handle(self, request: web.BaseRequest) -> web.Response:
        raw = await request.read()
        self.requests.append(RecordedRequest(
            method=request.method,
            path=request.path,
            headers=CIMultiDict(request.headers),
            json=json.loads(raw) if raw else None,
        ))
        queue = self._responses.get((request.method, request.path))
        if not queue:
            return web.Response(status=404)
        response = queue.pop(0) if len(queue) > 1 else queue[0]
        await asyncio.sleep(response.delay)
        return web.Response(
            status=response.status,
            text=response.body,
            content_type="application/json" if response.body is not None else None,
        )
