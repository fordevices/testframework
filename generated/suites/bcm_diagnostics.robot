*** Settings ***
Documentation     BCM diagnostic communication verification suite.
...               Covers version reporting, heartbeat, and UDS diagnostic session (stub mode).
Library           steps.bcm_diagnostics_steps.BcmDiagnosticsSteps

Suite Setup       The BCM environment is started in stub mode
Suite Teardown    The BCM environment is stopped

*** Test Cases ***
BCM Reports A Valid Semantic Version
    [Documentation]    Verify BCM returns a parseable semver string in stub mode.
    [Tags]             smoke    can
    The BCM version is requested
    The version should be a valid semver string

BCM Heartbeat Is Sent Without Error In Stub Mode
    [Documentation]    Heartbeat send must be a no-op and raise no exception in stub mode.
    [Tags]             smoke    can
    The BCM heartbeat is sent
    No CAN error should be raised

BCM Opens A Default Diagnostic Session
    [Documentation]    UDS DiagnosticSessionControl (0x10 0x01) returns positive response.
    [Tags]             regression    can
    A BCM default diagnostic session is requested
    The diagnostic session response should be acknowledged

BCM Version Matches Expected Stub Pattern
    [Documentation]    Version string must carry -stub suffix in stub mode.
    [Tags]             regression    can
    The BCM version is requested
    The version should match \\d+\\.\\d+\\.\\d+-stub
