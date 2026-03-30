# ECU Test Framework — Configuring For a New ECU

> **What this document is:** A complete step-by-step guide to onboarding
> one new ECU type into the framework. Follow this guide once per ECU type.
> Time to complete: 15–30 minutes depending on how many CAN IDs you have.

---

## What "Configuring for a new ECU" means

The framework is protocol-aware but ECU-agnostic. It knows how to send
CAN frames, LIN frames, and Ethernet packets — but it does not know
*which* frame IDs, *which* timing values, or *which* IP addresses belong
to your specific ECU.

Configuring for a new ECU means telling the framework:
- What CAN IDs your ECU uses
- What timing windows it expects
- What network addresses it lives on
- Whether physical hardware is attached or you are running in stub mode

All of this lives in a single YAML file. No code changes are needed.

---

## Step 1 — Gather ECU information

Before creating any files, collect the following from your ECU's
technical specification or CANdb (.dbc) file:

### CAN information
- [ ] Heartbeat / keepalive message ID (hex)
- [ ] Heartbeat expected interval (ms) — your config must send faster than this
- [ ] Diagnostic request ID (typically 0x7DF for OBD-II broadcast, or ECU-specific)
- [ ] Diagnostic response ID (typically 0x7E8, or ECU-specific)
- [ ] Bus bitrate (typically 250kbps or 500kbps)
- [ ] Any other message IDs you plan to test

### LIN information (if applicable)
- [ ] Serial port device (e.g. `/dev/ttyUSB0`)
- [ ] Baud rate (typically 9600 or 19200)

### Ethernet information (if applicable)
- [ ] ECU IP address
- [ ] ECU diagnostic port (e.g. 13400 for UDS over IP / DoIP)
- [ ] Network interface on the test PC (e.g. `eth0`, `enp3s0`)

### Power supply information
- [ ] Serial port for PSU (e.g. `/dev/ttyUSB1`)
- [ ] Required supply voltage (typically 12.6V for automotive)

---

## Step 2 — Create the ECU config folder

```bash
# Replace <ecu_name> with a short lowercase identifier for your ECU type
# Examples: bcm, ecu, tcm, adas, gateway
mkdir -p user_inputs/config/<ecu_name>
```

---

## Step 3 — Create the config YAML file

Create `user_inputs/config/<ecu_name>/<variant_name>.yaml`.

Use the annotated template below. Replace every value in angle brackets.
Remove the `# REQUIRED` / `# OPTIONAL` comments once filled in.

```yaml
# ═══════════════════════════════════════════════════════════
# ECU Configuration — <ECU Type> <Variant Name>
# Framework: ECU Test Framework
# ═══════════════════════════════════════════════════════════

ecu:
  name: "<Human readable ECU name>"          # REQUIRED  e.g. "Body Control Module"
  variant: "<variant identifier>"            # REQUIRED  e.g. "v1.2_production"
  type: "<ecu_type>"                         # REQUIRED  must match folder name e.g. "bcm"

can:
  interface: "<interface_name>"              # REQUIRED  "vcan0" for stub, "can0" for hardware
  bitrate: <bitrate_in_bps>                  # REQUIRED  e.g. 500000 or 250000
  ids:
    heartbeat:        <0xHEX>                # REQUIRED  keepalive message ID
    version_request:  <0xHEX>                # REQUIRED  UDS request ID
    version_response: <0xHEX>                # REQUIRED  UDS response ID
    # Add more IDs here as you add more test scenarios
    # door_lock_command:   0x210
    # door_lock_response:  0x211
  timings:
    heartbeat_interval_ms: <interval>        # REQUIRED  must be < ECU watchdog window
                                             #            rule of thumb: watchdog_window / 2.5
                                             #            e.g. 50ms watchdog → set 20ms here
    response_timeout_ms: <timeout>           # REQUIRED  how long to wait for ECU response
                                             #            start with 500ms, tune down later

lin:
  port: "<serial_port>"                      # OPTIONAL  e.g. "/dev/ttyUSB0"
  baudrate: <baudrate>                       # OPTIONAL  e.g. 19200
  stub_mode: <true|false>                    # REQUIRED  true = no LIN hardware attached

ethernet:
  interface: "<nic_name>"                    # OPTIONAL  e.g. "eth0" or "lo" for stub
  ecu_ip: "<ip_address>"                     # OPTIONAL  e.g. "192.168.1.100"
  ecu_port: <port_number>                    # OPTIONAL  e.g. 13400 for DoIP
  stub_mode: <true|false>                    # REQUIRED  true = no Ethernet hardware attached

psu:
  port: "<serial_port>"                      # OPTIONAL  e.g. "/dev/ttyUSB1"
  baudrate: <baudrate>                       # OPTIONAL  e.g. 9600
  voltage: <voltage>                         # OPTIONAL  e.g. 12.6
  stub_mode: <true|false>                    # REQUIRED  true = no PSU hardware attached
```

### Example — BCM v1 with real CAN hardware, everything else stubbed

```yaml
ecu:
  name: "Body Control Module"
  variant: "v1_production"
  type: "bcm"

can:
  interface: "can0"
  bitrate: 500000
  ids:
    heartbeat:        0x100
    version_request:  0x7DF
    version_response: 0x7E8
    door_lock_command:   0x210
    door_lock_response:  0x211
  timings:
    heartbeat_interval_ms: 20
    response_timeout_ms: 500

lin:
  port: "/dev/ttyUSB0"
  baudrate: 19200
  stub_mode: true

ethernet:
  interface: "lo"
  ecu_ip: "127.0.0.1"
  ecu_port: 13400
  stub_mode: true

psu:
  port: "/dev/ttyUSB1"
  baudrate: 9600
  voltage: 12.6
  stub_mode: false     # Real PSU attached
```

### Example — Same BCM, full stub mode for CI/development

```yaml
ecu:
  name: "Body Control Module"
  variant: "v1_stub"
  type: "bcm"

can:
  interface: "vcan0"
  bitrate: 500000
  ids:
    heartbeat:        0x100
    version_request:  0x7DF
    version_response: 0x7E8
    door_lock_command:   0x210
    door_lock_response:  0x211
  timings:
    heartbeat_interval_ms: 20
    response_timeout_ms: 500

lin:
  port: "/dev/ttyUSB0"
  baudrate: 19200
  stub_mode: true

ethernet:
  interface: "lo"
  ecu_ip: "127.0.0.1"
  ecu_port: 13400
  stub_mode: true

psu:
  port: "/dev/ttyUSB1"
  baudrate: 9600
  voltage: 12.6
  stub_mode: true
```

---

## Step 4 — Create the feature file folder

```bash
mkdir -p user_inputs/features/<ecu_name>
```

---

## Step 5 — Write your first feature file

Create `user_inputs/features/<ecu_name>/<test_area>.feature`.

Start with one scenario. You can add more scenarios and more feature files
incrementally. Every file in the folder will be picked up automatically.

```gherkin
Feature: <ECU Type> <Test Area>
  As a test engineer
  I want to <what you are testing>
  So that I can verify <what correct behaviour looks like>

  Background:
    Given the ECU is powered on and the CAN bus is connected

  Scenario: <Short description of happy path>
    When <action>
    Then <expected result>
```

See `user_inputs/features/README.md` for the list of available
Given/When/Then steps. If you need a step that does not exist,
see Step 6 below.

---

## Step 6 — Add step definitions (only if you need new steps)

If your feature file uses a `When` or `Then` that is not in the
existing step library, you need to add it.

Steps live in `steps/`. Each file corresponds to a feature area.

1. Create `steps/<ecu_name>_<area>_steps.py`
2. Follow the pattern in `steps/ecu_version_steps.py`
3. Add the new library import to `generated/resources/ecu_common.resource`

The Claude CLI prompt (`CLAUDE_CLI_PROMPT.md`) will generate new step
definition files from your feature file automatically.

---

## Step 7 — Verify the configuration

Run in stub mode first, regardless of whether hardware is attached.
This proves the config file is valid and the framework can load it.

```bash
./run.sh --ecu <ecu_name> --config <variant_name>.yaml --tags smoke
```

Expected output:
```
════════════════════════════════════════════════════════
  ECU Test Framework
  Run ID  : RUN_20250317_143022
  ECU     : <ecu_name>
  Config  : user_inputs/config/<ecu_name>/<variant_name>.yaml
  Tags    : smoke
  Results : executions/RUN_20250317_143022/
════════════════════════════════════════════════════════
```

Check `executions/RUN_<timestamp>/report.html` to confirm all tests passed.

---

## Step 8 — Switch to real hardware

Once stub mode passes, switch to real hardware by:

1. Change `can.interface` from `vcan0` to `can0` (or your actual interface)
2. Set `psu.stub_mode: false` if a PSU is attached
3. Set `lin.stub_mode: false` if a LIN transceiver is attached
4. Run again: `./run.sh --ecu <ecu_name> --config <variant_name>.yaml`

If the ECU does not respond, the most common causes are:
- Wrong CAN bitrate (check ECU spec — 250kbps and 500kbps are both common)
- Wrong CAN IDs (check .dbc file or ECU technical spec)
- Heartbeat interval too slow (reduce `heartbeat_interval_ms`)
- PSU not providing stable voltage before the test started

---

## Managing Multiple Variants

When you have multiple hardware variants of the same ECU (e.g. different
firmware versions, different hardware revisions), create one YAML per variant:

```
user_inputs/config/bcm/
├── bcm_v1_production.yaml
├── bcm_v2_production.yaml
├── bcm_v2_prototype.yaml
└── bcm_stub.yaml              ← always keep a stub version for development
```

Run the same feature files against different variants:

```bash
./run.sh --ecu bcm --config bcm_v1_production.yaml
./run.sh --ecu bcm --config bcm_v2_production.yaml
```

Compare results by opening the two `report.html` files side by side.
The `run_manifest.yaml` in each folder tells you exactly which config was used.

---

## Checklist — New ECU Onboarding Complete

- [ ] ECU technical spec reviewed, CAN IDs and timings recorded
- [ ] Config folder created: `user_inputs/config/<ecu_name>/`
- [ ] Config YAML created and validated: all required fields filled in
- [ ] Stub config created: `<ecu_name>_stub.yaml` with all `stub_mode: true`
- [ ] Feature folder created: `user_inputs/features/<ecu_name>/`
- [ ] At least one feature file written with at least one scenario
- [ ] Stub mode smoke test passed: `./run.sh --ecu <ecu_name> --config <ecu_name>_stub.yaml`
- [ ] Hardware smoke test passed (if hardware available)
- [ ] Results folder confirmed: `executions/RUN_<timestamp>/report.html` opens correctly
