"""Unit tests for CanManager — no hardware required."""
import pytest
from unittest.mock import MagicMock

from framework.hal.bus_interface import BusInterface
from framework.domain.can_manager import CanManager, STUB_VERSION


@pytest.fixture
def stub_bus():
    config = {"can": {"interface": "socketcan", "channel": "vcan0", "bitrate": 500000}}
    bus = BusInterface(config, stub_mode=True)
    bus.connect()
    return bus


@pytest.fixture
def can_manager(stub_bus):
    config = {"can": {"version_request_id": 0x7DF, "version_response_id": 0x7E8}}
    return CanManager(stub_bus, config)


def test_request_version_stub_returns_stub_string(can_manager):
    version = can_manager.request_version()
    assert version == STUB_VERSION


def test_request_version_stub_format(can_manager):
    import re
    version = can_manager.request_version()
    assert re.fullmatch(r"\d+\.\d+\.\d+-stub", version), f"Unexpected: {version}"


def test_send_heartbeat_stub_does_not_raise(can_manager):
    """send_heartbeat must be a no-op in stub mode."""
    can_manager.send_heartbeat()  # should not raise


def test_request_version_real_bus_sends_and_receives():
    """When not in stub mode, request_version sends and reads response."""
    mock_bus = MagicMock(spec=BusInterface)
    mock_bus.stub_mode = False
    mock_bus.receive.return_value = bytes([0x05, 0x49, 0x02, 0x01, 2, 7, 3, 0x00])
    config = {"can": {"version_request_id": 0x7DF, "version_response_id": 0x7E8}}
    manager = CanManager(mock_bus, config)
    version = manager.request_version()
    mock_bus.send.assert_called_once()
    assert version == "2.7.3"


def test_request_version_real_bus_timeout_raises():
    mock_bus = MagicMock(spec=BusInterface)
    mock_bus.stub_mode = False
    mock_bus.receive.return_value = None
    config = {"can": {"version_request_id": 0x7DF, "version_response_id": 0x7E8}}
    manager = CanManager(mock_bus, config)
    with pytest.raises(TimeoutError):
        manager.request_version()
