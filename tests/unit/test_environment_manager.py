"""Unit tests for EnvironmentManager lifecycle."""
import pytest
from framework.orchestration.environment_manager import EnvironmentManager


@pytest.fixture
def stub_config():
    return {
        "stub_mode": True,
        "can": {
            "interface": "socketcan",
            "channel": "vcan0",
            "bitrate": 500000,
            "heartbeat_id": 0x700,
            "version_request_id": 0x7DF,
            "version_response_id": 0x7E8,
        },
    }


def test_environment_manager_start_stop(stub_config, tmp_path):
    em = EnvironmentManager(stub_config, run_id="TEST_001")
    em.start()
    assert em.bus.connected
    assert em.can_manager is not None
    em.stop()
    assert not em.bus.connected


def test_environment_manager_idempotent_start(stub_config):
    em = EnvironmentManager(stub_config, run_id="TEST_002")
    em.start()
    em.start()  # must not raise or double-start monitor
    em.stop()


def test_environment_manager_idempotent_stop(stub_config):
    em = EnvironmentManager(stub_config, run_id="TEST_003")
    em.start()
    em.stop()
    em.stop()  # must not raise


def test_can_manager_version_stub(stub_config):
    em = EnvironmentManager(stub_config, run_id="TEST_004")
    em.start()
    version = em.can_manager.request_version()
    assert version == "1.0.0-stub"
    em.stop()


def test_run_id_stamped_in_log(stub_config, tmp_path, caplog):
    import logging
    with caplog.at_level(logging.INFO):
        em = EnvironmentManager(stub_config, run_id="RUN_STAMP_TEST")
        em.start()
        em.stop()
    assert any("RUN_STAMP_TEST" in r.message for r in caplog.records)
