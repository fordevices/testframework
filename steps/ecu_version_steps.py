"""Robot Framework step implementations for ECU version checks."""
from robot.api.deco import keyword
from robot.api import logger as rf_logger


class EcuVersionSteps:
    """BDD step library for version verification scenarios."""

    ROBOT_LIBRARY_SCOPE = "SUITE"

    def __init__(self):
        self._version: str | None = None

    @keyword("The ECU version is requested")
    def request_ecu_version(self):
        # EnvironmentManager is injected via RF variable ${ENV_MANAGER}
        from robot.libraries.BuiltIn import BuiltIn
        env = BuiltIn().get_variable_value("${ENV_MANAGER}")
        self._version = env.can_manager.request_version()
        rf_logger.info(f"ECU version reported: {self._version}")

    @keyword("The version should match ${expected_pattern}")
    def version_should_match(self, expected_pattern: str):
        import re
        if not re.fullmatch(expected_pattern, self._version or ""):
            raise AssertionError(
                f"Version '{self._version}' does not match pattern '{expected_pattern}'"
            )

    @keyword("The version should be a valid semver string")
    def version_should_be_valid_semver(self):
        import re
        semver_re = r"\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?"
        if not re.fullmatch(semver_re, self._version or ""):
            raise AssertionError(f"'{self._version}' is not a valid semver string")
