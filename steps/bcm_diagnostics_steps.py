"""Robot Framework step implementations for BCM diagnostic scenarios."""
import re
import logging

from robot.api.deco import keyword
from robot.api import logger as rf_logger

logger = logging.getLogger(__name__)

# UDS service byte for DiagnosticSessionControl (default session)
_UDS_DSC_REQUEST = bytes([0x02, 0x10, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00])
# Positive response SID: request SID | 0x40
_UDS_DSC_POS_RESP_SID = 0x50


class BcmDiagnosticsSteps:
    """BDD step library for BCM diagnostic verification scenarios."""

    ROBOT_LIBRARY_SCOPE = "SUITE"

    def __init__(self):
        self._version: str | None = None
        self._last_error: Exception | None = None
        self._diag_response: bytes | None = None
        self._env = None

    def _get_env(self):
        from robot.libraries.BuiltIn import BuiltIn
        return BuiltIn().get_variable_value("${ENV_MANAGER}")

    # ------------------------------------------------------------------
    # Given — environment lifecycle
    # ------------------------------------------------------------------

    @keyword("The BCM environment is started in stub mode")
    def start_bcm_environment_stub(self):
        import yaml
        from robot.libraries.BuiltIn import BuiltIn
        from framework.orchestration.environment_manager import EnvironmentManager
        config = yaml.safe_load(open("user_inputs/config/bcm/bcm_stub.yaml"))
        self._env = EnvironmentManager(config, "STUB_BCM")
        self._env.start()
        BuiltIn().set_suite_variable("${ENV_MANAGER}", self._env)
        rf_logger.info("BCM EnvironmentManager started in stub mode")

    @keyword("The BCM environment is stopped")
    def stop_bcm_environment(self):
        env = self._get_env()
        if env is not None:
            env.stop()
            rf_logger.info("BCM EnvironmentManager stopped")

    # ------------------------------------------------------------------
    # Version steps
    # ------------------------------------------------------------------

    @keyword("The BCM version is requested")
    def request_bcm_version(self):
        self._version = self._get_env().can_manager.request_version()
        rf_logger.info(f"BCM version reported: {self._version}")

    @keyword("The version should be a valid semver string")
    def version_should_be_valid_semver(self):
        semver_re = r"\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?"
        if not re.fullmatch(semver_re, self._version or ""):
            raise AssertionError(f"'{self._version}' is not a valid semver string")

    @keyword("The version should match ${expected_pattern}")
    def version_should_match(self, expected_pattern: str):
        if not re.fullmatch(expected_pattern, self._version or ""):
            raise AssertionError(
                f"Version '{self._version}' does not match pattern '{expected_pattern}'"
            )

    # ------------------------------------------------------------------
    # Heartbeat steps
    # ------------------------------------------------------------------

    @keyword("The BCM heartbeat is sent")
    def send_bcm_heartbeat(self):
        self._last_error = None
        try:
            self._get_env().can_manager.send_heartbeat()
            rf_logger.info("BCM heartbeat sent successfully")
        except Exception as exc:  # noqa: BLE001
            self._last_error = exc
            rf_logger.warn(f"BCM heartbeat raised: {exc}")

    @keyword("No CAN error should be raised")
    def no_can_error_should_be_raised(self):
        if self._last_error is not None:
            raise AssertionError(f"Unexpected CAN error: {self._last_error}")

    # ------------------------------------------------------------------
    # Diagnostic session steps
    # ------------------------------------------------------------------

    @keyword("A BCM default diagnostic session is requested")
    def request_bcm_diagnostic_session(self):
        env = self._get_env()
        bus = env.bus
        config = env.can_manager._config

        if bus.stub_mode:
            # Stub: synthesise a positive DiagnosticSessionControl response
            self._diag_response = bytes([0x03, _UDS_DSC_POS_RESP_SID, 0x01, 0x00,
                                         0x00, 0x00, 0x00, 0x00])
            rf_logger.info("BCM diagnostic session response (stub): "
                           f"{self._diag_response.hex()}")
            return

        diag_req_id = config.get("can", {}).get("diag_request_id", 0x726)
        timeout = config.get("can", {}).get("response_timeout_s", 1.0)
        bus.send(diag_req_id, _UDS_DSC_REQUEST)
        self._diag_response = bus.receive(timeout=timeout)
        rf_logger.info(f"BCM diagnostic session response: "
                       f"{self._diag_response.hex() if self._diag_response else 'None'}")

    @keyword("The diagnostic session response should be acknowledged")
    def diagnostic_session_should_be_acknowledged(self):
        if self._diag_response is None:
            raise AssertionError("No diagnostic session response received from BCM")
        if self._diag_response[1] != _UDS_DSC_POS_RESP_SID:
            raise AssertionError(
                f"Expected positive response SID 0x{_UDS_DSC_POS_RESP_SID:02X}, "
                f"got 0x{self._diag_response[1]:02X}"
            )
