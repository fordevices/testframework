*** Variables ***
${ECU_TYPE}       ecu
${CONFIG_FILE}    user_inputs/config/ecu/ecu_stub.yaml

*** Settings ***
Library    steps.ecu_version_steps.EcuVersionSteps      WITH NAME    EcuVersion
Library    steps.bcm_diagnostics_steps.BcmDiagnosticsSteps    WITH NAME    BcmDiagnostics
