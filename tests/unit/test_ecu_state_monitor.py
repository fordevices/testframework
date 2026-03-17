"""Unit tests for EcuStateMonitor threading behaviour."""
import time
import pytest
from unittest.mock import MagicMock, patch

from framework.hal.bus_interface import BusInterface
from framework.domain.ecu_state_monitor import EcuStateMonitor, HEARTBEAT_INTERVAL_S


@pytest.fixture
def stub_bus():
    config = {}
    bus = BusInterface(config, stub_mode=True)
    bus.connect()
    return bus


def test_monitor_starts_and_stops_cleanly(stub_bus):
    config = {"can": {"heartbeat_id": 0x700}}
    monitor = EcuStateMonitor(stub_bus, config)
    monitor.start()
    assert monitor.is_running
    monitor.stop()
    assert not monitor.is_running


def test_monitor_idempotent_start(stub_bus):
    config = {"can": {"heartbeat_id": 0x700}}
    monitor = EcuStateMonitor(stub_bus, config)
    monitor.start()
    monitor.start()  # second call must be safe
    assert monitor.is_running
    monitor.stop()


def test_monitor_stub_mode_does_not_send(stub_bus):
    """In stub mode no bus.send() should be called."""
    config = {"can": {"heartbeat_id": 0x700}}
    monitor = EcuStateMonitor(stub_bus, config)
    stub_bus.send = MagicMock()
    monitor.start()
    time.sleep(HEARTBEAT_INTERVAL_S * 3)
    monitor.stop()
    stub_bus.send.assert_not_called()


def test_monitor_real_bus_sends_heartbeats():
    """In real mode, send() must be called at heartbeat interval."""
    mock_bus = MagicMock(spec=BusInterface)
    mock_bus.stub_mode = False
    config = {"can": {"heartbeat_id": 0x700}}
    monitor = EcuStateMonitor(mock_bus, config)
    monitor.start()
    time.sleep(HEARTBEAT_INTERVAL_S * 5)
    monitor.stop()
    assert mock_bus.send.call_count >= 3


def test_heartbeat_interval_satisfies_con_t1():
    """CON-T1: interval must be <= 25ms (half the 50ms watchdog window)."""
    assert HEARTBEAT_INTERVAL_S <= 0.025, (
        f"Heartbeat interval {HEARTBEAT_INTERVAL_S*1000:.0f}ms exceeds 25ms safety margin"
    )
