Feature: ECU Version Check
  As a test engineer
  I want to verify the ECU firmware version
  So that I can confirm the correct firmware is flashed

  Scenario: ECU reports a valid semantic version
    Given the ECU environment is started in stub mode
    When the ECU version is requested
    Then the version should be a valid semver string
