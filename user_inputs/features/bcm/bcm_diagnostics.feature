Feature: BCM Diagnostics
  As a test engineer
  I want to verify BCM diagnostic communication over CAN
  So that basic ECU health and traceability can be confirmed before deeper testing

  @smoke @can
  Scenario: BCM reports a valid semantic version
    Given the BCM environment is started in stub mode
    When the BCM version is requested
    Then the version should be a valid semver string

  @smoke @can
  Scenario: BCM heartbeat is sent without error in stub mode
    Given the BCM environment is started in stub mode
    When the BCM heartbeat is sent
    Then no CAN error should be raised

  @regression @can
  Scenario: BCM opens a default diagnostic session
    Given the BCM environment is started in stub mode
    When a BCM default diagnostic session is requested
    Then the diagnostic session response should be acknowledged

  @regression @can
  Scenario: BCM version matches expected stub pattern
    Given the BCM environment is started in stub mode
    When the BCM version is requested
    Then the version should match \d+\.\d+\.\d+-stub
