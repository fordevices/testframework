import logging
import threading
from framework.hal.bus_interface import BusInterface
from framework.domain.can_manager import CanManager
from framework.domain.ecu_state_monitor import EcuStateMonitor
from framework.observation.log_generator import LogGenerator

logger = logging.getLogger(__name__)


class EnvironmentManager:
    """Orchestrates ECU test environment lifecycle (Layer 1)."""

    def __init__(self, config: dict, run_id: str):
        self.config = config
        self.run_id = run_id
        self._log_generator = LogGenerator(run_id)
        self._bus = BusInterface(config, stub_mode=config.get("stub_mode", True))
        self._can_manager = CanManager(self._bus, config)
        self._monitor = EcuStateMonitor(self._bus, config)
        self._started = False
        logger.info("[%s] EnvironmentManager initialised", self.run_id)

    def start(self):
        if self._started:
            logger.warning("[%s] EnvironmentManager.start() called but already running", self.run_id)
            return
        logger.info("[%s] Starting environment", self.run_id)
        self._bus.connect()
        self._monitor.start()
        self._started = True
        logger.info("[%s] Environment ready", self.run_id)

    def stop(self):
        if not self._started:
            return
        logger.info("[%s] Stopping environment", self.run_id)
        self._monitor.stop()
        self._bus.disconnect()
        self._started = False
        logger.info("[%s] Environment stopped", self.run_id)

    @property
    def can_manager(self) -> CanManager:
        return self._can_manager

    @property
    def log_generator(self) -> LogGenerator:
        return self._log_generator

    @property
    def bus(self) -> BusInterface:
        return self._bus
