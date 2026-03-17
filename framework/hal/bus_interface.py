import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)


class BusInterface:
    """Hardware Abstraction Layer for CAN bus (Layer 4).

    CON-C1: single threading.Lock guards all bus access.
    CON-P1: supports SocketCAN (Linux) and SLCAN/serial (Windows).
    CON-E1: connect() must be called after PsuController.power_on().
    stub_mode=True → no physical hardware required.
    """

    def __init__(self, config: dict, stub_mode: bool = True):
        self.stub_mode = stub_mode
        self._config = config
        self._lock = threading.Lock()
        self._bus = None  # python-can Bus — only created when not stub
        self._connected = False
        interface = config.get("can", {}).get("interface", "socketcan")
        channel = config.get("can", {}).get("channel", "vcan0")
        logger.debug("BusInterface init: stub=%s interface=%s channel=%s", stub_mode, interface, channel)

    def connect(self):
        if self.stub_mode:
            self._connected = True
            logger.info("BusInterface connected (stub)")
            return
        import can  # noqa: PLC0415 — never imported outside BusInterface
        with self._lock:
            interface = self._config.get("can", {}).get("interface", "socketcan")
            channel = self._config.get("can", {}).get("channel", "vcan0")
            bitrate = self._config.get("can", {}).get("bitrate", 500000)
            self._bus = can.interface.Bus(interface=interface, channel=channel, bitrate=bitrate)
            self._connected = True
        logger.info("BusInterface connected: %s/%s @ %d bps", interface, channel, bitrate)

    def disconnect(self):
        if self.stub_mode or self._bus is None:
            self._connected = False
            logger.info("BusInterface disconnected (stub)")
            return
        with self._lock:
            self._bus.shutdown()
            self._bus = None
            self._connected = False
        logger.info("BusInterface disconnected")

    def send(self, arb_id: int, data: bytes):
        if self.stub_mode:
            return
        import can  # noqa: PLC0415
        with self._lock:
            msg = can.Message(arbitration_id=arb_id, data=data, is_extended_id=False)
            self._bus.send(msg)

    def receive(self, timeout: float = 1.0) -> Optional[bytes]:
        if self.stub_mode:
            return None
        import can  # noqa: PLC0415  # noqa: F401
        with self._lock:
            msg = self._bus.recv(timeout=timeout)
        if msg is None:
            return None
        return bytes(msg.data)

    @property
    def connected(self) -> bool:
        return self._connected
