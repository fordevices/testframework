Feature: ECU Firmware Version Verification
  As a test engineer
  I want to confirm the ECU firmware version matches the release tag
  So that traceability is maintained

  Scenario: Stub mode returns known version string
    Given the ECU environment is started in stub mode
    When the ECU version is requested
    Then the version should match \d+\.\d+\.\d+-stub
