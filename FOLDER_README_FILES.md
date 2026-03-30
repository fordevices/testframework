# ECU Test Framework — Folder Instruction Files
# ═══════════════════════════════════════════════════════════════════════
# This document contains the content for every README/instruction file
# that should be placed in each folder of the project.
# The Setup Agent should create each file at the path shown.
# ═══════════════════════════════════════════════════════════════════════


# ───────────────────────────────────────────────────────────────────────
# FILE: user_inputs/features/README.md
# ───────────────────────────────────────────────────────────────────────

## user_inputs/features/ — Your Gherkin Test Scenarios

**This is where you write your tests.**

### Folder structure

```
features/
├── shared/          ← Scenarios that apply to all ECU types (e.g. power-on, version check)
├── bcm/             ← Scenarios specific to the Body Control Module
├── ecu/             ← Scenarios specific to the Engine Control Unit
└── <your_ecu>/      ← Create a folder for each ECU type you test
```

### How to add tests for a new ECU type

1. Create a subfolder with the ECU short name: `mkdir features/<ecu_name>/`
2. Create a `.feature` file inside it
3. Run: `./run.sh --ecu <ecu_name> --config <config_file>.yaml`

### Available Given/When/Then steps

#### Background (required at the start of every scenario)
```
Given the ECU is powered on and the CAN bus is connected
```

#### CAN steps
```
When I request the ECU version
When I send the <command_name> command
When I send CAN frame with ID <hex_id> and data <hex_data>
Then the ECU should respond with a valid version string
Then the version string should contain '<expected>'
Then the ECU should respond within <timeout_ms> milliseconds
Then the CAN response ID should be <hex_id>
```

#### To add a new step that does not exist here:
1. Add the step definition to `steps/<ecu_name>_steps.py`
2. Register it in `generated/resources/ecu_common.resource`
3. Use the Claude CLI prompt in `CLAUDE_CLI_PROMPT.md` to generate the step file

### Rules
- One feature per file
- File name should match the feature topic (snake_case): `door_lock_control.feature`
- Always include the Background step
- Tag every scenario: `@smoke` for fast checks, `@regression` for full runs
- Do not put feature files directly in `features/` root — always in a subfolder


# ───────────────────────────────────────────────────────────────────────
# FILE: user_inputs/config/README.md
# ───────────────────────────────────────────────────────────────────────

## user_inputs/config/ — ECU Configuration Files

**This is where you tell the framework about your ECU hardware.**

### Folder structure

```
config/
├── bcm/                     ← One folder per ECU type
│   ├── bcm_v1.yaml          ← One YAML per hardware variant
│   ├── bcm_v2.yaml
│   └── bcm_stub.yaml        ← Always keep a stub version (no hardware needed)
├── ecu/
│   ├── ecu_default.yaml
│   └── ecu_stub.yaml
└── <your_ecu>/
    └── <your_ecu>_stub.yaml ← Start here — get stub working before hardware
```

### Naming convention

`<ecu_type>_<variant_descriptor>.yaml`

Examples:
- `bcm_v1_production.yaml`
- `bcm_v2_prototype.yaml`
- `bcm_stub.yaml`
- `ecu_default.yaml`

### Stub vs hardware configs

Every ECU type should have at least two configs:
- A **stub config** (`stub_mode: true` everywhere) — runs on any machine, no hardware needed
- A **hardware config** (`stub_mode: false`, real port names) — runs on the bench PC

### How to use a config

```bash
./run.sh --ecu bcm --config bcm_v1.yaml
```

The `--config` argument is the filename only (not the full path).
The framework looks for it in `user_inputs/config/<ecu_name>/`.

### Full config reference

See `CONFIGURE_NEW_ECU.md` for a complete annotated template and examples.


# ───────────────────────────────────────────────────────────────────────
# FILE: user_inputs/features/shared/README.md
# ───────────────────────────────────────────────────────────────────────

## user_inputs/features/shared/ — Scenarios For All ECU Types

Put feature files here when the test applies to every ECU you test.

### Examples of shared scenarios
- Power-on and power-off verification
- ECU version / firmware identification
- Diagnostic session establishment (UDS)
- Heartbeat / keepalive verification
- Basic communication health check

### How shared tests run

```bash
# Run shared tests with a specific ECU config
./run.sh --ecu shared --config bcm/bcm_v1.yaml
```

Shared tests still need an ECU config because they need to know
which CAN IDs and timing values to use. Pass the config of the
ECU you are currently testing.


# ───────────────────────────────────────────────────────────────────────
# FILE: steps/README.md
# ───────────────────────────────────────────────────────────────────────

## steps/ — Step Definition Libraries

**Framework files — do not edit unless you are adding new test steps.**

### What lives here

Each Python file in this folder is a Robot Framework keyword library.
It maps Gherkin sentences (Given/When/Then) to Python method calls
that interact with the Domain Logic layer.

```
steps/
├── ecu_version_steps.py     ← Steps for ECU version feature
├── <ecu>_<area>_steps.py    ← One file per feature area per ECU type
└── README.md                ← This file
```

### When to add a new step file

When you write a Gherkin step (When/Then) that does not exist yet,
you need to create a step definition for it.

1. Create `steps/<ecu_name>_<area>_steps.py`
2. Use the Claude CLI prompt in `CLAUDE_CLI_PROMPT.md` with your
   feature file as input — it will generate the step file for you
3. Register the new library in `generated/resources/ecu_common.resource`

### Step file template

```python
from robot.api.deco import keyword
from robot.api import logger as rf_logger

class MyEcuAreaSteps:
    ROBOT_LIBRARY_SCOPE = "TEST SUITE"

    def __init__(self, can_manager):
        self.can_manager = can_manager

    @keyword("I send the <command> command")
    def i_send_the_command(self, command: str):
        rf_logger.info(f"Step: sending {command}")
        # call self.can_manager methods here
```

### Do not edit existing step files

Existing step files are stable. Adding to them is fine.
Changing existing keyword signatures will break running feature files.


# ───────────────────────────────────────────────────────────────────────
# FILE: executions/README.md
# ───────────────────────────────────────────────────────────────────────

## executions/ — Test Run Results

**Auto-generated by the framework — do not create or edit files here manually.**

### Structure

```
executions/
└── RUN_20250317_143022/     ← One folder per run, named by Run ID
    ├── report.html          ← Open this in a browser — visual pass/fail summary
    ├── log.html             ← Step-by-step execution log with keyword details
    ├── output.xml           ← Machine-readable results (for CI integration)
    ├── run.log              ← Python logging output, every line tagged with Run ID
    └── run_manifest.yaml    ← Run metadata: config used, tags, outcome, timestamp
```

### Finding a specific run

Run IDs are timestamp-based: `RUN_YYYYMMDD_HHMMSS`

```bash
# List all runs, most recent first
ls -lt executions/

# Find runs that failed
grep -l "status: FAILED" executions/*/run_manifest.yaml

# Find runs that used a specific config
grep -rl "bcm_v1.yaml" executions/*/run_manifest.yaml
```

### Archiving old runs

Old run folders can be safely deleted or archived.
They have no effect on future runs.

```bash
# Archive runs older than 30 days
find executions/ -maxdepth 1 -name "RUN_*" -mtime +30 | xargs -I{} mv {} /archive/
```


# ───────────────────────────────────────────────────────────────────────
# FILE: framework/README.md
# ───────────────────────────────────────────────────────────────────────

## framework/ — Framework Source Code

**Do not edit unless you are contributing to the framework itself.**

### Layer map

```
framework/
├── orchestration/        Layer 1 — Lifecycle management (power on/off, suite setup/teardown)
├── domain/               Layer 3 — Protocol logic (CAN frames, LIN schedules, heartbeat)
├── hal/                  Layer 4 — Hardware abstraction (python-can, serial, raw socket)
└── observation/          Layer 5 — Logging, reporting, run ID management
```

### Dependency rule

Dependencies only flow downward:
- Orchestration → Domain → HAL
- Observation is cross-cutting (used by all layers)
- No layer imports from a layer above it

### Extending the framework

To add support for a new protocol or a new hardware adapter:
1. Add a new class to `hal/` implementing `connect()`, `disconnect()`, `send()`, `receive()`
2. Add domain logic to `domain/` that uses the new HAL class
3. Add step definitions to `steps/`
4. Update `generated/resources/ecu_common.resource`

Use the Claude CLI prompt in `CLAUDE_CLI_PROMPT.md` to generate new
HAL or Domain classes from the interface contracts in `P5_interfaces.yaml`.


# ───────────────────────────────────────────────────────────────────────
# FILE: generated/README.md
# ───────────────────────────────────────────────────────────────────────

## generated/ — Auto-Generated Robot Framework Files

**Do not edit. These files are regenerated on every run.**

The framework reads your feature files from `user_inputs/features/`
and generates Robot Framework `.robot` suite files here automatically.

If you need to change what a generated suite does, change your
`.feature` file — not the generated `.robot` file.

```
generated/
├── suites/          ← Robot .robot test suite files (one per feature file)
└── resources/
    └── ecu_common.resource   ← Shared keyword wiring for all suites
```
