import logging
import threading

from framework.hal.bus_interface import BusInterface

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_S = 0.020  # 20ms — satisfies CON-T1 (50ms watchdog)


class EcuStateMonitor:
    """Sends periodic CAN heartbeats on a dedicated thread (Layer 3).

    CON-T1: heartbeat must arrive within 50ms window.
    CON-C1: uses BusInterface lock — never touches python-can directly.
    """

    def __init__(self, bus: BusInterface, config: dict):
        self._bus = bus
        self._config = config
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._heartbeat_id = config.get("can", {}).get("heartbeat_id", 0x700)
        self._heartbeat_payload = bytes([0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="EcuStateMonitor",
            daemon=False,
        )
        self._thread.start()
        logger.info("EcuStateMonitor started (interval=%.0fms)", HEARTBEAT_INTERVAL_S * 1000)

    def stop(self):
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        logger.info("EcuStateMonitor stopped")

    def _run(self):
        while not self._stop_event.wait(timeout=HEARTBEAT_INTERVAL_S):
            if not self._bus.stub_mode:
                self._bus.send(self._heartbeat_id, self._heartbeat_payload)

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()
