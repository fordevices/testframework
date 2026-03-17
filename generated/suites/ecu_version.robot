*** Settings ***
Documentation     ECU firmware version verification suite.
Library           steps.ecu_version_steps.EcuVersionSteps
Variables         generated/resources/ecu_common.resource

*** Test Cases ***
ECU Reports Valid Version In Stub Mode
    [Documentation]    Verify ECU returns a parseable version string (stub mode).
    The ECU version is requested
    The version should be a valid semver string
