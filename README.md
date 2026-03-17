# ECU Test Framework

Layered, hardware-decoupled automated test framework for bench-testing
RTOS-based ECUs over CAN, LIN, and Ethernet.

Tests are written in plain Gherkin. No Robot Framework knowledge required.

```
user_inputs/features/bcm/bcm_diagnostics.feature   ← you write this
user_inputs/config/bcm/bcm_stub.yaml               ← and this
./run.sh --ecu bcm --config bcm_stub.yaml           ← run this
executions/RUN_20260317_103005/report.html          ← read this
```

---

## Requirements

| Dependency | Version | Notes |
|---|---|---|
| Python | 3.11 | 3.10 will not work — type hints used throughout |
| Ubuntu | 20.04 / 22.04 | Primary target; Windows supported via SLCAN |
| can-utils | any | Provides `vcan` kernel module for virtual CAN |
| socat | any | Used in integration test helpers |

---

## 1 — Install system packages

```bash
sudo apt-get update
sudo apt-get install -y can-utils socat
```

**Python 3.11** — install via deadsnakes PPA (Ubuntu 20.04/22.04):

```bash
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev
```

> If the PPA is unavailable (air-gapped lab), compile from source:
> ```bash
> sudo apt-get install -y build-essential libssl-dev zlib1g-dev \
>     libffi-dev libsqlite3-dev wget
> wget https://www.python.org/ftp/python/3.11.9/Python-3.11.9.tgz
> tar xf Python-3.11.9.tgz && cd Python-3.11.9
> ./configure --prefix=$HOME/.local/python3.11 --enable-optimizations
> make -j$(nproc) && make install
> # then replace `python3.11` below with $HOME/.local/python3.11/bin/python3.11
> ```

---

## 2 — Set up virtual CAN (Linux only)

Required even in stub mode — the config references `vcan0` by name.

```bash
sudo modprobe vcan
sudo ip link add vcan0 type vcan
sudo ip link set up vcan0
```

Verify:

```bash
ip link show vcan0
# expected: ... vcan0: <NOARP,UP,LOWER_UP> ...
```

To make `vcan0` persistent across reboots, add to `/etc/rc.local` or a
systemd service. For bench use, re-running the three commands each boot is fine.

---

## 3 — Clone the repository

```bash
git clone https://github.com/fordevices/testframework.git
cd testframework
```

---

## 4 — Create the virtualenv and install Python packages

```bash
python3.11 -m venv ~/ecu-test-env
source ~/ecu-test-env/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Verify the key packages:

```bash
python -c "import robot; print('RF', robot.version.VERSION)"
python -c "import can; print('python-can', can.__version__)"
# expected: RF 6.1.1 / python-can 4.3.1
```

> The virtualenv path `~/ecu-test-env` is hardcoded in `run.sh` and
> `smoke_test.sh`. If you use a different path, update both scripts.

---

## 5 — Run the smoke test

```bash
bash smoke_test.sh
```

Expected output:

```
=========================================
 ECU Test Framework — Smoke Test
=========================================
  [PASS] Python version: 3.11.x
  [PASS] Robot Framework: 6.1.1
  [PASS] python-can: 4.3.1
  [PASS] vcan0: UP
  [PASS] pytest: 15 passed
  [PASS] Run folder created: executions/RUN_...
  [PASS] Run ID stamped in log
  [PASS] run_manifest.yaml has run_id
=========================================
SMOKE TEST: PASSED
```

All 8 checks must pass before running real tests. If `vcan0: DOWN` appears,
re-run Step 2 and retry.

---

## 6 — Run the BCM example suite

```bash
./run.sh --ecu bcm --config bcm_stub.yaml --tags smoke
```

Results are written to `executions/RUN_<timestamp>/`. Open `report.html`
in a browser to see pass/fail per test case.

---

## Project structure

```
testframework/
├── user_inputs/               ← everything you write lives here
│   ├── config/
│   │   ├── bcm/               ← one YAML per BCM variant
│   │   └── ecu/               ← one YAML per ECU variant
│   └── features/
│       ├── bcm/               ← Gherkin scenarios for BCM
│       ├── ecu/               ← Gherkin scenarios for ECU
│       └── shared/            ← scenarios that apply to any ECU
│
├── framework/                 ← framework source — do not edit
│   ├── orchestration/         ← Layer 1: EnvironmentManager
│   ├── domain/                ← Layer 3: CanManager, EcuStateMonitor
│   ├── hal/                   ← Layer 4: BusInterface
│   └── observation/           ← Layer 5: LogGenerator
│
├── steps/                     ← Robot keyword libraries — do not edit
├── generated/                 ← auto-generated suites/resources — do not edit
├── tests/unit/                ← pytest unit tests (no hardware required)
│
├── executions/                ← one folder per run, never overwritten
│   └── RUN_YYYYMMDD_HHMMSS/
│       ├── report.html        ← open this in a browser
│       ├── log.html           ← step-by-step debug log
│       ├── run.log            ← Python log, every line tagged with RUN_ID
│       └── run_manifest.yaml  ← what ran, which config, when
│
├── run.sh                     ← entry point for all test runs
├── smoke_test.sh              ← environment health check
└── requirements.txt           ← pip dependencies
```

---

## Running tests

```bash
# All tests for an ECU
./run.sh --ecu bcm --config bcm_stub.yaml

# Smoke tests only
./run.sh --ecu bcm --config bcm_stub.yaml --tags smoke

# Against real hardware
./run.sh --ecu bcm --config bcm_hardware.yaml --tags regression
```

---

## Adding a new ECU type

See [`CONFIGURE_NEW_ECU.md`](CONFIGURE_NEW_ECU.md) for the full guide.
Short version: add a YAML in `user_inputs/config/<ecu>/`, add feature
files in `user_inputs/features/<ecu>/`, run `./run.sh`.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'steps'` | Run via `./run.sh`, not `robot` directly — `run.sh` sets `PYTHONPATH` |
| `BusInterface failed to connect` | Check `vcan0` is up: `ip link show vcan0` |
| `No module named 'robot'` | Virtualenv not active or wrong Python: `source ~/ecu-test-env/bin/activate` |
| `python3.11: command not found` | See Step 1 — install via PPA or compile from source |
| Smoke test `vcan0: DOWN` | Re-run Step 2; `modprobe vcan` requires sudo |
| Tests pass but `${ENV_MANAGER}` is None | Suite Setup keyword missing from `.robot` file — check `generated/suites/` |

---

## Further reading

- [`README_HOW_TO_USE.md`](README_HOW_TO_USE.md) — day-to-day usage guide
- [`CONFIGURE_NEW_ECU.md`](CONFIGURE_NEW_ECU.md) — onboarding a new ECU type
