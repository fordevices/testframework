# ECU Test Framework — How To Use This Framework

> **What this document is:** The complete operational guide for running tests.
> Start here if you want to test an ECU today.
> No prior knowledge of Robot Framework or python-can is required.

---

## The Three Things You Need To Know

1. **You write Gherkin.** Drop a `.feature` file in `user_inputs/features/`.
2. **You write YAML.** Drop an ECU config in `user_inputs/config/`.
3. **You run one command.** `./run.sh --ecu <ecu_name> --config <config_file>`

Everything else — Robot suites, log files, reports, execution folders — is
generated automatically. You never edit anything outside `user_inputs/`.

---

## Prerequisites

- Ubuntu 22.04 VM with the framework installed (see `INSTALL.md`)
- Virtual CAN loaded: `sudo modprobe vcan && sudo ip link add dev vcan0 type vcan && sudo ip link set up vcan0`
- Virtual environment activated: `source ~/ecu-test-env/bin/activate`

---

## Folder Structure — What You Own vs What The Framework Owns

```
ecu_test_framework/
│
├── user_inputs/                   ← ★ EVERYTHING YOU TOUCH LIVES HERE
│   │
│   ├── features/                  ← ★ YOUR GHERKIN TEST SCENARIOS
│   │   ├── shared/                ←   Scenarios that apply to all ECU types
│   │   ├── bcm/                   ←   Scenarios specific to Body Control Module
│   │   ├── ecu/                   ←   Scenarios specific to Engine Control Unit
│   │   └── README.md              ←   Instructions for writing feature files
│   │
│   └── config/                    ← ★ YOUR ECU CONFIGURATION FILES
│       ├── bcm/                   ←   One YAML per BCM variant
│       │   ├── bcm_v1.yaml
│       │   └── bcm_v2.yaml
│       ├── ecu/                   ←   One YAML per ECU variant
│       │   └── ecu_default.yaml
│       └── README.md              ←   Instructions for writing config files
│
├── framework/                     ← FRAMEWORK — do not edit
├── generated/                     ← AUTO-GENERATED — do not edit
├── steps/                         ← STEP LIBRARIES — do not edit (unless adding new keywords)
│
└── executions/                    ← ALL RUN RESULTS — do not edit, just read
    ├── RUN_20250317_143022/        ←   One folder per run, forever
    │   ├── report.html            ←   Open this in a browser
    │   ├── log.html               ←   Detailed step-by-step log
    │   ├── output.xml             ←   Machine-readable (for CI systems)
    │   ├── run.log                ←   Python log, every line tagged with RUN_ID
    │   └── run_manifest.yaml      ←   What ran, when, outcome, config used
    └── RUN_20250317_161045/
        └── ...
```

---

## Running Tests

### Run all tests for a specific ECU

```bash
./run.sh --ecu bcm --config bcm_v1.yaml
```

### Run only smoke-tagged tests

```bash
./run.sh --ecu bcm --config bcm_v1.yaml --tags smoke
```

### Run multiple tag filters (AND logic)

```bash
./run.sh --ecu bcm --config bcm_v1.yaml --tags "smoke AND version"
```

### Run against a different ECU variant

```bash
./run.sh --ecu bcm --config bcm_v2.yaml --tags smoke
```

### Run shared tests that apply to all ECUs

```bash
./run.sh --ecu shared --config bcm_v1.yaml
```

---

## Reading Results

After every run, a new folder appears under `executions/`.
The folder name is the Run ID — e.g. `RUN_20250317_143022`.

**To see what happened:** open `executions/RUN_<timestamp>/report.html` in a browser.

**To debug a failure:** open `log.html` — it shows every keyword executed,
every variable value, and every Python log line in sequence.

**To find a specific run in the logs:** every line in `run.log` contains the
Run ID. Search for `RUN_20250317_143022` to find all lines from that run.

**To understand what a run used:** open `run_manifest.yaml`:

```yaml
run_id:         RUN_20250317_143022
status:         PASSED
ecu:            bcm
config_file:    user_inputs/config/bcm/bcm_v1.yaml
tag_filter:     "smoke"
timestamp_end:  "2025-03-17 14:30:45"
exit_code:      0
```

---

## Writing Feature Files

Feature files live in `user_inputs/features/<ecu_name>/`.
They are written in Gherkin — plain English structured as Given/When/Then.

**You do not write Robot Framework files.** The framework generates those.

### Example feature file

```gherkin
Feature: BCM Door Lock Control
  As a test engineer
  I want to command the BCM to lock and unlock doors
  So that I can verify the door actuator response over CAN

  Scenario: Lock all doors
    Given the ECU is powered on and the CAN bus is connected
    When I send the lock all doors command
    Then the BCM should respond with lock confirmation

  Scenario: Unlock all doors
    Given the ECU is powered on and the CAN bus is connected
    When I send the unlock all doors command
    Then the BCM should respond with unlock confirmation
```

### Rules for feature files

- One feature per file. File name matches the feature name (snake_case).
- Every scenario must start with the standard Background step:
  `Given the ECU is powered on and the CAN bus is connected`
- Use the step library reference (`steps/README.md`) to see available steps.
- If a step you need does not exist, add it to `steps/` and document it.
- Tag scenarios with `[Tags]` for filtering: `@smoke`, `@regression`, `@can`, `@lin`

---

## Adding a New ECU Type

See `CONFIGURE_NEW_ECU.md` for the complete step-by-step guide.

Short version:
1. Create `user_inputs/config/<ecu_name>/` and add a YAML config file
2. Create `user_inputs/features/<ecu_name>/` and add feature files
3. Run `./run.sh --ecu <ecu_name> --config <config_file>`

---

## Common Problems

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| `Config file not found` | Wrong filename in `--config` | Check spelling, must be in `user_inputs/config/<ecu>/` |
| `BusInterface failed to connect` | vcan0 not loaded or hardware not attached | Run `sudo modprobe vcan && sudo ip link set up vcan0` |
| `No response (timeout)` | ECU not responding or wrong CAN IDs | Check config YAML — are the CAN IDs correct for your ECU? |
| `EcuStateMonitor stopped after 0 heartbeats` | Bus connect failed before monitor started | Check the bus interface name in config matches your hardware |
| Tests pass but wrong ECU | Old config file used | Check `run_manifest.yaml` in the results folder — which config was actually used? |

---

## Interpreting Pass / Fail

**PASSED** — every test case in every executed suite passed. The ECU responded
correctly to every command within the configured timeout.

**FAILED** — one or more test cases failed. Open `report.html` to see which ones.
Open `log.html` to see the exact step that failed and the Python log output at that point.
The Run ID in `run.log` will show the full debug trace.

A failed run does not mean the framework is broken. It means the ECU did not
behave as the test expected — which is exactly what the framework is for.
