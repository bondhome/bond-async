"""Bond Local API wrapper."""
import asyncio
import contextlib
import random
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional, TypeVar

from aiohttp import ClientSession, ClientTimeout
from aiohttp.client_exceptions import ClientOSError, ServerDisconnectedError

from bond_async.bond_type import BondType
from .json_codec import loads
from .action import Action
from .requestor_uuid import RequestorUUID

_T = TypeVar("_T")


class Bond:
    """Bond API."""

    def __init__(
            self,
            host: str,
            token: str,
            requestor_uuid: RequestorUUID = RequestorUUID.ANONYMOUS,
            *,
            session: Optional[ClientSession] = None,
            timeout: Optional[ClientTimeout] = None,
    ):
        """Initialize Bond with provided host and token."""
        if not requestor_uuid.is_allowed():
            raise ValueError(f"Requestor UUID {requestor_uuid} is not allowed. Please use a requestor UUID with a "
                             f"number greater than 0xA0.")
        self._requestor_uuid = requestor_uuid
        self._session_uuid = uuid.uuid4().hex[:4]
        self._host = host
        self._token = token
        self._timeout = timeout
        self._session = session

    async def version(self) -> dict:
        """Return the version of Bond reported by API."""
        return await self.__get("/v2/sys/version")

    async def bond_type(self) -> BondType:
        """Return the BondType based on the serial number reported by API."""
        version = await self.version()
        return BondType.from_serial(version["bondid"])

    async def token(self) -> dict:
        """Return the token after power rest or proof of ownership event."""
        return await self.__get("/v2/token")

    async def bridge(self) -> dict:
        """Return the name and location of the bridge."""
        return await self.__get("/v2/bridge")

    async def set_bluelight_brightness(self, brightness: int) -> None:
        """Set the brightness of the blue light on the bridge. Accepts values from 0 to 255."""
        if brightness < 0 or brightness > 255:
            raise ValueError("Brightness must be between 0 and 255")
        await self.__patch("/v2/bridge", {"bluelight": brightness})

    async def devices(self) -> List[str]:
        """Return the list of available device IDs reported by API."""
        json = await self.__get("/v2/devices")
        return [key for key in json if not key.startswith("_") and isinstance(json[key], dict)]

    async def device(self, device_id: str) -> dict:
        """Return main device metadata reported by API."""
        return await self.__get(f"/v2/devices/{device_id}")

    async def device_properties(self, device_id: str) -> dict:
        """Return device properties reported by API."""
        return await self.__get(f"/v2/devices/{device_id}/properties")

    async def device_state(self, device_id: str) -> dict:
        """Return current device state reported by API."""
        return await self.__get(f"/v2/devices/{device_id}/state")

    async def device_skeds(self, device_id: str) -> dict:
        """Return current device schedules reported by API."""
        return await self.__get(f"/v2/devices/{device_id}/skeds")

    async def action(self, device_id: str, action: Action) -> None:
        """Execute given action for a given device."""
        if action.name == Action.SET_STATE_BELIEF:
            await self.__patch(f"/v2/devices/{device_id}/state", action.argument)
        else:
            await self.__put(f"/v2/devices/{device_id}/actions/{action.name}", action.argument)

    async def supports_groups(self) -> bool:
        """Return 'True' if the Bond supports the Groups feature."""
        json = await self.__get("/v2/")
        return "groups" in json

    async def groups(self) -> List[str]:
        """Return the list of available group IDs reported by API."""
        json = await self.__get("/v2/groups")
        return [key for key in json if not key.startswith("_") and type(json[key]) is dict]

    async def group(self, group_id: str) -> dict:
        """Return main group metadata reported by API."""
        return await self.__get(f"/v2/groups/{group_id}")

    async def group_properties(self, group_id: str) -> dict:
        """Return group properties reported by API."""
        return await self.__get(f"/v2/groups/{group_id}/properties")

    async def group_state(self, group_id: str) -> dict:
        """Return current group state reported by API."""
        return await self.__get(f"/v2/groups/{group_id}/state")

    async def group_skeds(self, group_id: str) -> dict:
        """Return current group schedules reported by API."""
        return await self.__get(f"/v2/groups/{group_id}/skeds")

    async def group_action(self, group_id: str, action: Action) -> None:
        """Execute given action for a given group."""
        if action.name == Action.SET_STATE_BELIEF:
            await self.__patch(f"/v2/groups/{group_id}/state", action.argument)
        else:
            await self.__put(f"/v2/groups/{group_id}/actions/{action.name}", action.argument)

    async def signal_scan_start(
            self,
            freq: Optional[int] = None,
            modulation: Optional[str] = None,
            deviation: Optional[int] = None,
    ) -> None:
        """Start scanning for an RF or IR signal. Bond Bridge only.

        freq is in kHz; without it the Bridge scans all RF frequencies (38
        scans IR). modulation is "OOK" (the default) or "GFSK", which needs
        deviation. Raises ClientResponseError (400) if a scan is running.
        """
        body: Dict[str, Any] = {}
        if freq is not None:
            body["freq"] = freq
        if modulation is not None:
            body["modulation"] = modulation
        if deviation is not None:
            body["deviation"] = deviation
        await self.__put("/v2/signal/scan", body)

    async def signal_scan_status(self) -> dict:
        """Return the progress of the current or last scan: running, success, progress, freq, modulation."""
        return await self.__get("/v2/signal/scan")

    async def signal_scan_stop(self) -> None:
        """Stop the scan and discard its result."""
        await self.__request("DELETE", "/v2/signal/scan")

    async def signal_scan_result(self) -> Optional[dict]:
        """Return the signal the last scan found, or None if it found none (yet).

        The signal has the fields signal_transmit takes: freq, bps, reps,
        modulation, deviation, encoding and data.
        """
        return await self.__get("/v2/signal/scan/signal")

    async def scan_for_signal(
            self,
            freq: Optional[int] = None,
            modulation: Optional[str] = None,
            deviation: Optional[int] = None,
            *,
            poll_interval: float = 1.0,
    ) -> Optional[dict]:
        """Scan, wait for the scan to end, and return the signal found, or None.

        The Bridge ends a scan that finds nothing by itself. To give up
        sooner, cancel this call (with asyncio.wait_for, for example): the
        scan is then stopped on the Bridge.
        """
        await self.signal_scan_start(freq, modulation, deviation)
        try:
            status = await self.signal_scan_status()
            while status["running"]:
                await asyncio.sleep(poll_interval)
                status = await self.signal_scan_status()
        except BaseException:
            # Leave no scan running behind a caller that gave up. Stopping is
            # best effort: the error that got us here is the one to report.
            with contextlib.suppress(Exception):
                await self.signal_scan_stop()
            raise
        if not status["success"]:
            return None
        return await self.signal_scan_result()

    async def signal_transmit(
            self,
            *,
            freq: int,
            data: str,
            bps: int,
            reps: int = 1,
            encoding: Optional[str] = None,
            modulation: Optional[str] = None,
            deviation: Optional[int] = None,
    ) -> None:
        """Transmit an RF or IR signal from the Bridge, not tied to a device. Bond Bridge only.

        freq is in kHz (below 1000 is IR). encoding is "cq" (the Bridge's
        default) or "hex"; modulation is "OOK" (the default) or "GFSK". A
        signal from signal_scan_result can be passed as keyword arguments:
        signal_transmit(**signal).
        """
        body: Dict[str, Any] = {"freq": freq, "data": data, "bps": bps, "reps": reps}
        if encoding is not None:
            body["encoding"] = encoding
        if modulation is not None:
            body["modulation"] = modulation
        if deviation is not None:
            body["deviation"] = deviation
        await self.__put("/v2/signal/tx", body)

    async def signal_transmit_scanned(self) -> None:
        """Transmit the signal the last scan found."""
        await self.__put("/v2/signal/tx", {"use_scan": True})

    async def signal_transmit_cancel(self) -> None:
        """Stop the transmission in progress, and drop any queued transmissions and scans."""
        await self.__request("DELETE", "/v2/signal/tx")

    async def __get(self, path: str) -> Any:
        return await self.__request("GET", path, parse=True)

    async def __patch(self, path: str, json: Any) -> None:
        await self.__request("PATCH", path, json=json)

    async def __put(self, path: str, json: Any) -> None:
        await self.__request("PUT", path, json=json)

    async def __request(self, method: str, path: str, *, json: Any = None, parse: bool = False) -> Any:
        """Send one request to the Bond and raise on an error status.

        With parse, return the JSON body, or None for a response with no
        content (204).
        """
        async def request(session: ClientSession) -> Any:
            headers = {"BOND-Token": self._token, "BOND-UUID": self.__create_message_id()}
            # The session's own timeout when none was given: timeout=None
            # would mean no timeout at all.
            timeout = self._timeout if self._timeout is not None else session.timeout
            async with session.request(
                    method,
                    f"http://{self._host}{path}",
                    headers=headers,
                    json=json,
                    timeout=timeout,
            ) as response:
                response.raise_for_status()
                if not parse or response.status == 204:
                    return None
                return await response.json(loads=loads)

        return await self.__call(request)

    async def __call(self, handler: Callable[[ClientSession], Awaitable[_T]]) -> _T:
        if not self._session:
            async with ClientSession() as request_session:
                return await handler(request_session)
        else:
            try:
                return await handler(self._session)
            except (ClientOSError, ServerDisconnectedError):
                # bond has a short connection close time
                # so we need to retry if we idled for a bit
                return await handler(self._session)

    def __create_message_id(self) -> str:
        """Create a unique hex message ID.
        The first 2 characters is the requestor_uuid (in hex),
        the next 4 characters are always the same for a session,
        and the last 10 characters are random."""
        return (
            f"{self._requestor_uuid.hex_value()}"
            f"{self._session_uuid}"
            f"{random.randint(0, 0xFFFFFFFF):010x}"
        ).lower()
