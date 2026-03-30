# ECU Test Framework — Design Provenance

> **What this document is:** How this framework came to exist, the reasoning
> behind every structural decision, and the design principles it follows.
> Read this before reading any other document.

---

## Origin

This framework was designed through an AI-assisted software design process
following IEEE SWEBOK (Software Engineering Body of Knowledge) principles
and the IEEE 1016 standard for Software Design Descriptions.

The design process was intentional and sequential — not a code dump.
Each layer of the architecture was reasoned before any code was written.

---

## The Design Process

The framework was built through a six-phase agent pipeline.
Each phase produced a structured artifact (YAML) that fed the next phase,
and a human-readable document (Markdown) that became this documentation.
A human architect reviewed and approved each phase before the next ran.

| Phase | Agent | Output | Purpose |
|-------|-------|--------|---------|
| P1 | Context Agent | `system_context.yaml` | System boundary, actors, external interfaces, constraints |
| P2 | QAS Agent | `quality_attributes.yaml` | Quality scenarios that justify every architectural decision |
| P3 | Architecture Agent | `adr_*.md` | Formal records of every structural decision and its rationale |
| P4 | Decomposition Agent | `component_registry.yaml` | Layer breakdown, component inventory, dependency map |
| P5 | Interface Agent | `interfaces.yaml` | Method contracts, concurrency model, error handling |
| P6 | Requirements Agent | `requirements_backlog.yaml` | Atomic FR/NFR per component, agent-ready task cards |

The code was generated last — from the requirements backlog — using Claude CLI
with a prompt that carried the full architectural context.

---

## Core Design Decisions

### Why a layered architecture?

The framework must run on a workstation with no HIL hardware.
The same test scenario must work with a virtual CAN adapter today
and a real CANable tomorrow, with zero changes to the test logic.

This requires strict separation between *what you are testing* (Specification layer)
and *how you talk to the hardware* (HAL layer). Every layer can be replaced
independently without touching the others.

### Why Gherkin feature files as the user-facing interface?

Test engineers should not need to understand Robot Framework internals
to write tests. Gherkin (Given/When/Then) is readable by anyone —
engineers, QA leads, project managers. The framework translates it
to Robot Framework automatically.

The user writes English. The framework handles everything else.

### Why Robot Framework as the test runner?

Robot Framework provides built-in HTML reporting, keyword abstraction,
suite/test lifecycle management, and a mature library ecosystem.
It is the industry standard for automotive test automation.
It was chosen over pytest-bdd because its reporting layer is significantly
richer and requires no custom tooling.

### Why pytest alongside Robot Framework?

Robot Framework is the acceptance test runner (Gherkin → full stack).
pytest is the unit test runner (Python domain logic in isolation).
They serve different purposes and never overlap.
Domain logic bugs are caught by pytest before they ever reach Robot.

### Why a dedicated EcuStateMonitor thread?

RTOS-based ECUs have a CAN watchdog. If the heartbeat message does not
arrive within a 50ms window, the ECU enters a safety fault state and
stops responding to all commands.

The test runner is sequential and can pause for hundreds of milliseconds
between steps. A dedicated background thread is the only reliable way
to guarantee the heartbeat is never delayed by test execution.

### Why a threading.Lock in BusInterface?

The EcuStateMonitor thread and the test runner both send CAN frames.
Without a lock, two threads can call python-can's `bus.send()` simultaneously,
corrupting the frame or causing a crash.

The lock lives in BusInterface — the single point through which all CAN
traffic flows. Neither EcuStateMonitor nor CanManager touches python-can
directly. This is the resolution of constraint CON-C1 identified during
the P1 context analysis.

### Why stub mode driven by config, not code?

Switching between virtual hardware (vcan0) and real hardware (can0, /dev/ttyUSB0)
should never require a code change. It should require changing one line in a
YAML config file. Stub mode is a config concern, not a code concern.

### Why one execution folder per run?

Test runs are ephemeral but their results are not. Every run needs to be
reproducible and auditable — you need to know exactly what config was used,
what tags were filtered, what the outcome was, and what every log line said.
Overwriting a single results folder loses that history.

The run ID (timestamp-based) stamps every log line, the folder name, and
the manifest file, creating an unambiguous chain from execution to evidence.

---

## What This Framework Is Not

- **Not a replacement for HIL.** It is a fast, cheap alternative for
  functional and regression testing at the bench. HIL provides
  closed-loop simulation; this framework provides open-loop command/response.

- **Not a complete automotive test solution.** FlexRay, optical protocols,
  and production CI/CD integration are out of scope for this version.

- **Not a GUI tool.** The interface is the CLI. Reports are viewed in a browser.

---

## Key Constraints (from P1 Context Analysis)

| ID | Constraint | Architectural Impact |
|----|-----------|---------------------|
| CON-T1 | CAN heartbeat must arrive within 50ms | Dedicated EcuStateMonitor thread |
| CON-E1 | ECU needs stable 12.6V before any comms | PsuController called before bus connect |
| CON-P1 | Must run on Linux and Windows | HAL abstracts SocketCAN vs SLCAN |
| CON-P2 | Python 3.10+, Robot Framework 6.x | All libraries pinned to compatible versions |
| CON-C1 | Two threads share one CAN bus handle | threading.Lock in BusInterface |

---

## Design Principles Applied

1. **Separation of concerns** — what you test (Specification) is independent
   of how you communicate (HAL). Adding a new ECU type does not touch existing code.

2. **Open/Closed Principle** — the framework is open for extension (add new ECU configs,
   new feature files, new step libraries) and closed for modification
   (existing tests are not affected by new additions).

3. **Fail loudly, fail early** — if the bus cannot connect, the entire suite
   aborts immediately with a clear error. Silent failures that produce
   misleading green results are worse than immediate failures.

4. **Config over code** — hardware differences, ECU variants, timing parameters,
   and stub mode are all config. Code handles logic; config handles environment.

5. **Every run is traceable** — run ID, config file, tag filter, timestamp,
   and outcome are written to the manifest. No run is anonymous.
