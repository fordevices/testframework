import logging
from framework.hal.bus_interface import BusInterface

logger = logging.getLogger(__name__)

STUB_VERSION = "1.0.0-stub"


class CanManager:
    """Domain logic for CAN bus interactions (Layer 3)."""

    def __init__(self, bus: BusInterface, config: dict):
        self._bus = bus
        self._config = config
        self._version_request_id = config.get("can", {}).get("version_request_id", 0x7DF)
        self._version_response_id = config.get("can", {}).get("version_response_id", 0x7E8)

    def request_version(self) -> str:
        if self._bus.stub_mode:
            logger.debug("stub_mode: returning stub version")
            return STUB_VERSION
        payload = bytes([0x02, 0x09, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00])
        self._bus.send(self._version_request_id, payload)
        response = self._bus.receive(timeout=1.0)
        if response is None:
            raise TimeoutError("No version response from ECU")
        major = response[4]
        minor = response[5]
        patch = response[6]
        return f"{major}.{minor}.{patch}"

    def send_heartbeat(self):
        if self._bus.stub_mode:
            return
        hb_id = self._config.get("can", {}).get("heartbeat_id", 0x700)
        payload = bytes([0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
        self._bus.send(hb_id, payload)
