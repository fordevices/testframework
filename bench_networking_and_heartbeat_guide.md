# Bench Network Setup & ECU Heartbeat Guide
### For the ECU Test Framework — Ubuntu VM + Windows Laptop + Cisco Switch + Controller

> **Who this is for:** A computer science graduate who knows programming but is
> new to bench networking and automotive test environments.
> Every networking term is explained the first time it appears.

---

## Table of Contents

1. [Your Bench — What You Have](#1-your-bench--what-you-have)
2. [Networking Concepts You Need First](#2-networking-concepts-you-need-first)
3. [Option A — Direct Peer-to-Peer (No Switch)](#3-option-a--direct-peer-to-peer-no-switch)
4. [Option B — Switch in the Loop (Recommended)](#4-option-b--switch-in-the-loop-recommended)
5. [VMware Networking — The Part Everyone Gets Wrong](#5-vmware-networking--the-part-everyone-gets-wrong)
6. [Configuration Steps — Every Device](#6-configuration-steps--every-device)
7. [Adding More Controllers Over Time](#7-adding-more-controllers-over-time)
8. [Heartbeat Check in Robot / Gherkin](#8-heartbeat-check-in-robot--gherkin)

---

## 1. Your Bench — What You Have

```
┌─────────────────────────────────────────────────────────────────┐
│                        YOUR BENCH                               │
│                                                                 │
│  ┌──────────────┐    ┌──────────────────────────────────────┐  │
│  │  Controller  │    │         Windows Laptop               │  │
│  │  (ECU/DUT)   │    │                                      │  │
│  │              │    │  ┌─────────────────────────────────┐ │  │
│  │  Ethernet ●──┼──┐ │  │  VMware Workstation             │ │  │
│  │  port        │  │ │  │  ┌───────────────────────────┐  │ │  │
│  └──────────────┘  │ │  │  │   Ubuntu VM               │  │ │  │
│                    │ │  │  │   (ECU Test Framework)    │  │ │  │
│                    │ │  │  │   Robot + Gherkin         │  │ │  │
│  ┌─────────────────┼─┼──┼──┼── virtual Ethernet ●     │  │ │  │
│  │  Cisco Switch / │ │  │  └───────────────────────────┘  │ │  │
│  │  Router         │ │  └─────────────────────────────────┘ │  │
│  │                 │ │                                      │  │
│  │  ●●●●●●●●●●●●●  │ │  Physical Ethernet ●────────────────┘  │
│  │  ports          │ │                                         │
│  └─────────────────┘ └──────────────────────────────────────┘  │
│           │                        │                            │
│           └────────────────────────┘                            │
│                    cable                                         │
└─────────────────────────────────────────────────────────────────┘
```

**The challenge:** Your test software runs inside a VM inside a laptop.
The controller is a physical box on the bench. Getting them to talk
requires understanding three layers: the physical cable, the switch,
and VMware's virtual networking.

---

## 2. Networking Concepts You Need First

Before choosing a connection option, you need five concepts.
Each one builds on the last.

---

### 2.1 IP Address — The House Number

An IP address is like a house number on a street.
Every device on a network needs one so other devices know where to send data.

```
Format:   192.168.1.10
          └──┬──┘ └┬┘
         network  host
         part     number
```

Example addresses on your bench:
- Controller:      `192.168.1.100`
- Ubuntu VM:       `192.168.1.50`
- Windows Laptop:  `192.168.1.10`

---

### 2.2 Subnet — The Street

A **subnet** (short for subnetwork) is the "street" that groups devices together.
Devices on the **same subnet** can talk to each other directly.
Devices on **different subnets** need a router to pass messages between them.

Think of it like apartments in a building:
- Same floor (same subnet) → walk down the hall to talk
- Different floor (different subnet) → must use the elevator (router)

**Subnet mask** tells a device which part of the IP address is the "street"
and which part is the "house number":

```
IP address:    192.168.1.100
Subnet mask:   255.255.255.0   (also written as /24)
               └────┬────┘└┬┘
               "street"  "house number"

Translation:   Street = 192.168.1
               House  = 100

Any device with IP 192.168.1.anything is on the same street.
Your bench should use 192.168.1.0/24 for all devices.
That gives you addresses from 192.168.1.1 to 192.168.1.254 — 254 devices.
```

**Rule number one for your bench:**
Every device — controller, Ubuntu VM, Windows laptop — must have
an IP address that starts with `192.168.1.` or they cannot talk to each other.

---

### 2.3 Gateway — The Mailbox at the End of the Street

A **gateway** (or **default gateway**) is where a device sends traffic
that is destined for a different subnet or the internet.

On your bench, **there is no internet**. This is an isolated bench network.
You still need to configure a gateway address on each device, but nothing
will actually be at that address. Use `192.168.1.1` as the gateway — it
points at the Cisco switch/router, which will be the "router" for the bench
even though it does not connect anywhere external.

---

### 2.4 Switch vs Router — Two Different Jobs

People use these words interchangeably but they do completely different things:

```
SWITCH — connects devices on the SAME network
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Think of it as a power strip for network cables.
Plug in 8 devices, they can all talk to each other.
It does NOT assign IP addresses.
It does NOT connect to the internet.
It just passes traffic between its ports.

ROUTER — connects DIFFERENT networks together
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Think of it as a traffic cop at an intersection.
It sits between your bench network and the outside world.
It reads IP addresses and decides which direction to send traffic.
Your Cisco device can act as BOTH a switch and a router.

YOUR BENCH: You only need the SWITCH part.
The router part is irrelevant because you have no internet connection.
```

---

### 2.5 DHCP vs Static IP — Automatic vs Manual Addresses

**DHCP** (Dynamic Host Configuration Protocol) is the automatic way.
A DHCP server hands out IP addresses like a receptionist handing out visitor badges.
When a device connects, it asks "what's my address?" and the server answers.

**Static IP** means you type the address in manually and it never changes.

**For a bench network: always use static IPs.**

Reasons:
- No DHCP server to run (the Cisco can do it, but it adds complexity)
- Your test scripts connect to `192.168.1.100` — if the controller gets a
  different address every time it reboots, your scripts break
- Debugging is much easier when you always know exactly who has which address

---

### 2.6 Ping — The "Are You There?" Test

`ping` sends a small packet to an IP address and waits for a reply.
It is the most important diagnostic tool you have.

```bash
ping 192.168.1.100       # "Hey controller, are you there?"
                         # Reply means: cable OK, IP OK, device alive
                         # No reply means: one of those three things is broken
```

Always ping before running any tests. If ping fails, tests will fail.

---

## 3. Option A — Direct Peer-to-Peer (No Switch)

### What it looks like

```
┌─────────────────┐                    ┌──────────────────────┐
│   Controller    │                    │   Ubuntu VM          │
│                 │                    │   (inside VMware)    │
│  IP: 192.168.1.100                  │  IP: 192.168.1.50    │
│  Mask: /24      │◄── Ethernet ──────►│  Mask: /24           │
│                 │    cable           │                      │
└─────────────────┘    (crossover      └──────────────────────┘
                        or modern
                        straight-
                        through)
```

### How it works

You connect one cable directly from the controller's Ethernet port
to the Windows laptop's Ethernet port. VMware bridges the VM's
virtual network card to the laptop's physical card.

### Pros
- Zero configuration on a switch
- Fastest path to getting something working
- Good for initial bringup of one controller

### Cons
- Only works with ONE controller
- You use up the laptop's only Ethernet port
- Adding a second controller means buying a USB Ethernet adapter
- Not scalable — do not use this as your permanent setup

### When to use it
Only for day-one bringup to verify the controller responds before
investing time in the full switch setup.

---

## 4. Option B — Switch in the Loop (Recommended)

### What it looks like

```
                    ┌─────────────────────────────┐
                    │      Cisco Switch/Router     │
                    │                             │
                    │  [1] [2] [3] [4] [5] ...   │
                    └──┬───┬───┬─────────────────┘
                       │   │   │
              ┌────────┘   │   └────────────────────┐
              │            │                        │
              ▼            ▼                        ▼
   ┌──────────────┐  ┌──────────────┐   ┌──────────────────────┐
   │ Controller 1 │  │ Controller 2 │   │   Windows Laptop     │
   │ 192.168.1.100│  │ 192.168.1.101│   │   192.168.1.10       │
   │  (ECU/DUT)   │  │  (future)    │   │                      │
   └──────────────┘  └──────────────┘   │  ┌────────────────┐  │
                                        │  │  Ubuntu VM     │  │
                                        │  │  192.168.1.50  │  │
                                        │  └────────────────┘  │
                                        └──────────────────────┘
```

### Why this is the right choice

- Add controllers by plugging in a cable — no reconfiguration
- All devices see each other at all times
- The switch handles all the traffic routing between devices on the bench
- Isolated from the internet — nothing leaves the bench network

### The switch is just a traffic director

```
ANALOGY: The switch is like a receptionist in a small office.

When Controller 1 wants to talk to the Ubuntu VM:
1. Controller 1 tells the receptionist (switch): 
   "I have a message for 192.168.1.50"
2. The receptionist looks up which desk that is
3. The receptionist walks the message directly to that desk
4. No one else in the office sees the message

That's it. The switch learns which device is on which port
and routes traffic between them. You don't need to program it
for a basic bench setup — plug it in and it works.
```

---

## 5. VMware Networking — The Part Everyone Gets Wrong

This is the most confusing part because you have a computer inside a computer.

### The Three VMware Network Modes

VMware gives your VM three ways to connect to the network.
Only one is right for your bench.

```
┌──────────────────────────────────────────────────────────────────┐
│  MODE 1: NAT (Network Address Translation)                       │
│                                                                  │
│  VM ──► VMware pretends to be the VM ──► Laptop's network       │
│                                                                  │
│  The VM gets its own private IP inside VMware's bubble.          │
│  The controller CANNOT reach the VM directly.                   │
│  The VM CAN reach the internet (through the laptop).            │
│                                                                  │
│  ✗ DO NOT USE FOR YOUR BENCH                                     │
│    The controller cannot initiate connections to the VM.         │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  MODE 2: Host-Only                                               │
│                                                                  │
│  VM ◄──► Windows Laptop (internal only)                         │
│                                                                  │
│  The VM can only talk to the Windows laptop.                     │
│  It CANNOT reach the controller or the switch.                   │
│                                                                  │
│  ✗ DO NOT USE FOR YOUR BENCH                                     │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  MODE 3: Bridged ← USE THIS ONE                                  │
│                                                                  │
│  VM ◄──► Physical Ethernet port ◄──► Switch ◄──► Controller    │
│                                                                  │
│  VMware makes the VM appear as if it is a REAL PHYSICAL DEVICE  │
│  plugged directly into the switch.                               │
│  The controller sees the VM as just another device on the bench. │
│  The VM gets its own IP address on the bench subnet.             │
│                                                                  │
│  ✓ USE THIS FOR YOUR BENCH                                       │
└──────────────────────────────────────────────────────────────────┘
```

### Bridge explained like you are 10 years old

Imagine your bedroom is the Ubuntu VM.
The front door of your house is the Windows laptop's Ethernet port.
The street outside is the bench network with the switch and controller.

**NAT** = Your mum goes outside and does errands for you.
The neighbours (controller) don't even know you exist — they only know your mum.

**Host-Only** = You can only talk to people inside your own house.
The front door is locked from the outside.

**Bridged** = You get your own key to the front door.
You walk outside yourself and talk directly to the neighbours (controller).
The neighbours know your name (your IP address), not your mum's.

**That's bridged networking.** The VM gets its own IP on the real network
and appears as a real device to everyone else.

---

## 6. Configuration Steps — Every Device

### 6.1 Bench IP Address Plan

Write this down before touching any device.

| Device | IP Address | Subnet Mask | Gateway |
|--------|-----------|------------|---------|
| Cisco Switch (management) | 192.168.1.1 | 255.255.255.0 | — |
| Windows Laptop | 192.168.1.10 | 255.255.255.0 | 192.168.1.1 |
| Ubuntu VM | 192.168.1.50 | 255.255.255.0 | 192.168.1.1 |
| Controller #1 | 192.168.1.100 | 255.255.255.0 | 192.168.1.1 |
| Controller #2 (future) | 192.168.1.101 | 255.255.255.0 | 192.168.1.1 |
| Controller #3 (future) | 192.168.1.102 | 255.255.255.0 | 192.168.1.1 |

Reserve 192.168.1.1–49 for infrastructure (switch, router, future devices).
Reserve 192.168.1.50–99 for test PCs and VMs.
Reserve 192.168.1.100–199 for controllers (ECUs under test).

---

### 6.2 Cisco Switch Configuration

Connect a console cable (or USB-to-serial adapter) from your laptop to the
Cisco switch's console port. Open a terminal: `putty` on Windows or
`screen /dev/ttyUSB0 9600` on Linux.

```
! ── Enter privileged mode ──────────────────────────────────────
Switch> enable
Switch# configure terminal

! ── Set a hostname so you know what you are talking to ─────────
Switch(config)# hostname BENCH-SW
BENCH-SW(config)#

! ── Create VLAN 1 interface and assign management IP ───────────
! (VLAN = Virtual LAN. Think of it as a labeled group of ports.
!  VLAN 1 is the default. We use it for everything on this bench.)
BENCH-SW(config)# interface vlan 1
BENCH-SW(config-if)# ip address 192.168.1.1 255.255.255.0
BENCH-SW(config-if)# no shutdown
BENCH-SW(config-if)# exit

! ── Turn off spanning tree portfast delay on access ports ───────
! (Spanning tree is a loop-prevention protocol. PortFast makes
!  ports come up instantly instead of waiting 30 seconds.
!  Use it on every port connected to an end device, not other switches.)
BENCH-SW(config)# spanning-tree portfast default

! ── Configure each port connected to an end device ──────────────
! Repeat for each port you plug a device into (1, 2, 3, 4...)
BENCH-SW(config)# interface range FastEthernet0/1 - 8
BENCH-SW(config-if-range)# switchport mode access
BENCH-SW(config-if-range)# switchport access vlan 1
BENCH-SW(config-if-range)# spanning-tree portfast
BENCH-SW(config-if-range)# no shutdown
BENCH-SW(config-if-range)# exit

! ── Disable routing (we only need switching, not routing) ───────
! If your Cisco is a Layer 3 switch (has routing capability):
BENCH-SW(config)# no ip routing

! ── Save configuration so it survives a power cycle ─────────────
BENCH-SW(config)# end
BENCH-SW# write memory
Building configuration...
[OK]
```

**Verification — from your laptop after setup:**
```bash
ping 192.168.1.1    # Should reply — proves switch is reachable
```

---

### 6.3 Windows Laptop Configuration

Open: Control Panel → Network and Internet → Network Connections

Right-click the Ethernet adapter → Properties → Internet Protocol Version 4 (TCP/IPv4) → Properties

```
○ Use the following IP address:
    IP address:      192.168.1.10
    Subnet mask:     255.255.255.0
    Default gateway: 192.168.1.1

○ Use the following DNS server addresses:
    Preferred DNS:   (leave blank — no internet, no DNS needed)
```

Click OK. Click OK.

**Verification:**
```cmd
ipconfig
# Should show: IPv4 Address . . . . . . : 192.168.1.10
ping 192.168.1.1    # Switch
```

---

### 6.4 VMware — Set Bridged Networking

In VMware Workstation:
1. With the Ubuntu VM powered off, go to **VM → Settings**
2. Click **Network Adapter**
3. Select **Bridged: Connected directly to the physical network**
4. Click **Configure Adapters**
5. In the list, **uncheck everything except your physical Ethernet adapter**
   (it will say something like "Intel Ethernet" or "Realtek" — NOT Wi-Fi)
6. Click OK → OK

```
WHY uncheck Wi-Fi?
If both Ethernet and Wi-Fi are checked, VMware might bridge through Wi-Fi
instead of Ethernet. Your controller is on Ethernet, not Wi-Fi.
Explicitly tell VMware which physical adapter to use.
```

---

### 6.5 Ubuntu VM Configuration

Boot the VM. Configure a static IP.

**Method 1 — Netplan (Ubuntu 20.04+, recommended):**

```bash
# Find your Ethernet interface name first
ip link show
# Look for something like: ens33, eth0, enp0s3
# It will NOT be 'lo' (that's the loopback — internal only)

# Edit the netplan config
sudo nano /etc/netplan/00-installer-config.yaml
```

Replace the file contents with:

```yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    ens33:                        # ← replace with YOUR interface name
      dhcp4: no
      addresses:
        - 192.168.1.50/24         # ← Ubuntu VM static IP
      routes:
        - to: default
          via: 192.168.1.1        # ← Switch as gateway
      nameservers:
        addresses: []             # ← No DNS — isolated bench network
```

```bash
# Apply the configuration
sudo netplan apply

# Verify
ip addr show ens33
# Should show: inet 192.168.1.50/24

# Test connectivity
ping 192.168.1.1      # Switch
ping 192.168.1.100    # Controller (once it's configured)
```

**Method 2 — nmcli (if NetworkManager is in use):**

```bash
# Find interface name
nmcli device status

# Set static IP
nmcli con mod "Wired connection 1" \
    ipv4.method manual \
    ipv4.addresses 192.168.1.50/24 \
    ipv4.gateway 192.168.1.1 \
    ipv4.dns ""

nmcli con up "Wired connection 1"

# Verify
ping 192.168.1.100
```

---

### 6.6 Controller Configuration

This depends entirely on your controller model.
The general principle is the same regardless of the interface.

**What you need to set on the controller:**
```
IP address:      192.168.1.100
Subnet mask:     255.255.255.0
Default gateway: 192.168.1.1
```

**Common ways controllers expose network configuration:**
- A web interface (connect first via USB, set IP, then connect via Ethernet)
- A serial console command (e.g. `set ip 192.168.1.100 255.255.255.0`)
- A vendor configuration tool
- Editing a config file on an SD card or flash storage

Check your controller's technical manual for the exact procedure.

**Verification — from Ubuntu VM:**
```bash
ping 192.168.1.100
# If you get replies: you are done. Controller is reachable.
# If no reply: check cable, check controller IP, check switch port is up
```

---

## 7. Adding More Controllers Over Time

This is why you chose the switch — it requires almost no work.

### Physical steps (literally just plug in a cable)

```
1. Assign the new controller a static IP: 192.168.1.101, .102, etc.
2. Plug an Ethernet cable from the controller to any free switch port.
3. Done.
```

The switch automatically learns which device is on which port.
No switch reconfiguration is needed for basic setups.

### Test framework steps

Add a new entry to your ECU config registry:

```yaml
# user_inputs/config/controller2/ctrl2_default.yaml
ecu:
  name: "Controller 2"
  variant: "default"
  type: "controller2"

ethernet:
  interface: "ens33"      # Ubuntu VM's Ethernet interface — same for all controllers
  ecu_ip: "192.168.1.101" # ← only this changes per controller
  ecu_port: 13400
  stub_mode: false
```

Run tests against the new controller:
```bash
./run.sh --ecu controller2 --config ctrl2_default.yaml
```

### Network diagram as you scale

```
                    ┌─────────────────────────────────┐
                    │         Cisco Switch             │
                    │  [1]  [2]  [3]  [4]  [5]  [6]  │
                    └───┬────┬────┬────┬───────────────┘
                        │    │    │    │
            ┌───────────┘    │    │    └─────────────────┐
            │                │    │                      │
            ▼                ▼    ▼                      ▼
     ┌─────────────┐  ┌──────────────┐  ┌──────────────┐ ┌──────────────┐
     │  Windows    │  │ Controller 1 │  │ Controller 2 │ │ Controller 3 │
     │  Laptop     │  │ 192.168.1.100│  │ 192.168.1.101│ │ 192.168.1.102│
     │  +VMware    │  │  BCM         │  │  ECU         │ │  TCM         │
     │  Ubuntu VM  │  └──────────────┘  └──────────────┘ └──────────────┘
     │ .10 / .50   │
     └─────────────┘

All devices: 192.168.1.x/24
One cable per device.
No reconfiguration when adding new controllers.
```

---

## 8. Heartbeat Check in Robot / Gherkin

### What "bench is up" means technically

Before running any ECU tests, you need to verify:
1. The Ubuntu VM can reach the controller over Ethernet (network layer)
2. The controller's diagnostic port is accepting connections (application layer)
3. The controller is responding to protocol-level requests (ECU layer)

This is your "bench is up" check. It runs before every test suite.

### The three-layer heartbeat model

```
Layer 3 — ECU alive?        Can the ECU respond to a diagnostic request?
              │
Layer 2 — Port open?        Is the controller's TCP/UDP port accepting connections?
              │
Layer 1 — Network alive?    Can we ping the controller IP?
              │
        [bench is up]
```

Each layer check is a prerequisite for the one above it.
If Layer 1 fails (no ping), don't try Layer 2. Report immediately.

---

### 8.1 The Feature File

```gherkin
# user_inputs/features/shared/bench_health.feature
# ═══════════════════════════════════════════════════════════════
# USER INPUT — Bench Health Check Feature
# Run this before any ECU-specific test suite.
# Verifies the network and controller are ready to accept tests.
# ═══════════════════════════════════════════════════════════════

Feature: Bench Health Check
  As a test engineer
  I want to verify the bench is fully operational before running ECU tests
  So that test failures are caused by ECU behaviour, not infrastructure problems

  Scenario: Network layer is reachable
    Given the bench network is configured
    When I ping the controller at the configured IP address
    Then the controller should respond to ping within 2 seconds

  Scenario: Diagnostic port is accepting connections
    Given the bench network is configured
    When I attempt a TCP connection to the controller diagnostic port
    Then the port should accept the connection within 3 seconds

  Scenario: Controller responds to a diagnostic heartbeat request
    Given the bench network is configured
    And the controller diagnostic port is open
    When I send an Ethernet diagnostic heartbeat request
    Then the controller should respond within the configured timeout
    And the response should indicate the controller is in a ready state

  Scenario: Full bench readiness — all layers green
    Given the bench network is configured
    When I run the full bench health check
    Then all three connectivity layers should be healthy
    And the bench status should be reported as READY
```

---

### 8.2 The Robot Suite

```robotframework
# generated/suites/bench_health.robot
# Auto-generated from: user_inputs/features/shared/bench_health.feature
# DO NOT EDIT — regenerated on each run

*** Settings ***
Documentation       Bench Health Check Suite
...                 Runs before any ECU-specific tests.
...                 Verifies network → port → ECU diagnostic layers.

Library             OperatingSystem
Library             Collections
Resource            ${CURDIR}/../resources/ecu_common.resource

Suite Setup         Environment Power On
Suite Teardown      Environment Power Off

*** Variables ***
${CONFIG_FILE}      ${EXECDIR}/user_inputs/config/ecu/ecu_default.yaml
${RUN_ID}           PLACEHOLDER

*** Test Cases ***

Network Layer Is Reachable
    [Documentation]    Layer 1: ICMP ping to controller IP
    [Tags]             bench-health    smoke    network    layer1
    Given The Bench Network Is Configured
    When I Ping The Controller At The Configured IP Address
    Then The Controller Should Respond To Ping Within 2 Seconds

Diagnostic Port Is Accepting Connections
    [Documentation]    Layer 2: TCP socket connect to diagnostic port
    [Tags]             bench-health    smoke    network    layer2
    Given The Bench Network Is Configured
    When I Attempt A TCP Connection To The Controller Diagnostic Port
    Then The Port Should Accept The Connection Within 3 Seconds

Controller Responds To Diagnostic Heartbeat
    [Documentation]    Layer 3: Application-level heartbeat over Ethernet
    [Tags]             bench-health    smoke    ethernet    layer3
    Given The Bench Network Is Configured
    And The Controller Diagnostic Port Is Open
    When I Send An Ethernet Diagnostic Heartbeat Request
    Then The Controller Should Respond Within The Configured Timeout
    And The Response Should Indicate The Controller Is In A Ready State

Full Bench Readiness Check
    [Documentation]    All three layers — single pass/fail for suite gates
    [Tags]             bench-health    smoke    gate
    Given The Bench Network Is Configured
    When I Run The Full Bench Health Check
    Then All Three Connectivity Layers Should Be Healthy
    And The Bench Status Should Be Reported As READY
```

---

### 8.3 The Step Definitions

```python
# steps/bench_health_steps.py
"""
Step Definitions: Bench Health Check
Layer: Specification (Layer 2)

Maps Gherkin sentences to BenchHealthChecker methods.
These steps verify the bench infrastructure before any ECU tests run.

Three-layer check:
  Layer 1 — ICMP ping          (network reachable?)
  Layer 2 — TCP socket connect (port open?)
  Layer 3 — Diagnostic request (ECU responsive?)
"""

import socket
import subprocess
import time
import logging
from typing import Optional
from robot.api.deco import keyword
from robot.api import logger as rf_logger

logger = logging.getLogger(__name__)


class BenchHealthSteps:
    """
    Robot Framework keyword library for bench health check steps.
    Injected with eth_stack (EthStack domain object) and config dict.
    """

    ROBOT_LIBRARY_SCOPE = "TEST SUITE"

    # Bench status values reported in the final health check
    STATUS_READY   = "READY"
    STATUS_DEGRADED = "DEGRADED"
    STATUS_DOWN    = "DOWN"

    def __init__(self, eth_stack, config: dict):
        self.eth  = eth_stack
        self.cfg  = config
        self.ecu_ip   = config["ethernet"]["ecu_ip"]
        self.ecu_port = config["ethernet"]["ecu_port"]
        self.stub_mode = config["ethernet"].get("stub_mode", True)

        # State carried between steps in a scenario
        self._ping_result:    Optional[bool]  = None
        self._port_result:    Optional[bool]  = None
        self._heartbeat_result: Optional[dict] = None
        self._bench_status:   str = self.STATUS_DOWN

    # ── Given steps ──────────────────────────────────────────────────────

    @keyword("the bench network is configured")
    def the_bench_network_is_configured(self):
        """
        Verifies that the config contains a valid IP and port.
        Does NOT test connectivity — just validates config is present.
        """
        if not self.ecu_ip:
            raise AssertionError(
                "Bench health check failed: ecu_ip not set in config. "
                "Set ethernet.ecu_ip in your ECU YAML config file."
            )
        if not self.ecu_port:
            raise AssertionError(
                "Bench health check failed: ecu_port not set in config. "
                "Set ethernet.ecu_port in your ECU YAML config file."
            )
        rf_logger.info(
            f"Bench config confirmed — target: {self.ecu_ip}:{self.ecu_port}"
        )

    @keyword("the controller diagnostic port is open")
    def the_controller_diagnostic_port_is_open(self):
        """
        Precondition: requires port check to have been run and passed.
        Used in scenarios that depend on port connectivity.
        """
        if self._port_result is None:
            # Port check not yet run — run it now
            self.i_attempt_a_tcp_connection_to_the_controller_diagnostic_port()
        if not self._port_result:
            raise AssertionError(
                f"Precondition failed: diagnostic port {self.ecu_ip}:{self.ecu_port} "
                f"is not open. Cannot proceed with heartbeat check."
            )

    # ── When steps ───────────────────────────────────────────────────────

    @keyword("I ping the controller at the configured IP address")
    def i_ping_the_controller_at_the_configured_ip_address(self):
        """
        Layer 1 check: ICMP ping.
        Uses the system ping command — works on both Linux and Windows.
        Stores result in self._ping_result for the Then step to assert on.
        """
        if self.stub_mode:
            rf_logger.info(f"[STUB] Ping to {self.ecu_ip} — stub mode, returning success")
            self._ping_result = True
            return

        rf_logger.info(f"Pinging {self.ecu_ip} ...")
        try:
            # -c 1 = send one packet; -W 2 = wait 2 seconds for reply
            result = subprocess.run(
                ["ping", "-c", "1", "-W", "2", self.ecu_ip],
                capture_output=True,
                timeout=5
            )
            self._ping_result = (result.returncode == 0)
            if self._ping_result:
                rf_logger.info(f"Ping to {self.ecu_ip}: SUCCESS")
            else:
                rf_logger.warn(f"Ping to {self.ecu_ip}: NO REPLY")
        except subprocess.TimeoutExpired:
            rf_logger.warn(f"Ping to {self.ecu_ip}: TIMEOUT")
            self._ping_result = False
        except Exception as e:
            rf_logger.warn(f"Ping to {self.ecu_ip}: ERROR — {e}")
            self._ping_result = False

    @keyword("I attempt a TCP connection to the controller diagnostic port")
    def i_attempt_a_tcp_connection_to_the_controller_diagnostic_port(self):
        """
        Layer 2 check: TCP socket connect.
        Proves the controller's application stack is alive and listening.
        A successful connect (even without sending data) proves the port is open.
        """
        if self.stub_mode:
            rf_logger.info(
                f"[STUB] TCP connect to {self.ecu_ip}:{self.ecu_port} — stub, returning success"
            )
            self._port_result = True
            return

        rf_logger.info(f"TCP connect to {self.ecu_ip}:{self.ecu_port} ...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        try:
            sock.connect((self.ecu_ip, self.ecu_port))
            self._port_result = True
            rf_logger.info(f"TCP connect to {self.ecu_ip}:{self.ecu_port}: SUCCESS")
        except (socket.timeout, ConnectionRefusedError, OSError) as e:
            self._port_result = False
            rf_logger.warn(f"TCP connect to {self.ecu_ip}:{self.ecu_port}: FAILED — {e}")
        finally:
            sock.close()

    @keyword("I send an Ethernet diagnostic heartbeat request")
    def i_send_an_ethernet_diagnostic_heartbeat_request(self):
        """
        Layer 3 check: application-level heartbeat over Ethernet.
        Sends a minimal UDS TesterPresent (0x3E) request over UDP/IP.
        This is the DoIP (Diagnostics over IP) equivalent of a CAN heartbeat.

        TesterPresent (UDS service 0x3E, subfunction 0x80):
          Tells the ECU "I am here, stay awake, don't close the diagnostic session."
          It is the standard keepalive for UDS-over-Ethernet.
          The ECU responds with 0x7E 0x00 if healthy, or a NRC if faulted.
        """
        if self.stub_mode:
            rf_logger.info("[STUB] Heartbeat request — returning stub healthy response")
            self._heartbeat_result = {
                "success": True,
                "response_code": 0x7E,
                "controller_state": "READY",
                "latency_ms": 0
            }
            return

        # UDS TesterPresent: service 0x3E, subfunction 0x80 (suppressPosRspMsgIndicationBit=0)
        heartbeat_payload = bytes([0x02, 0x3E, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
        rf_logger.info(
            f"Sending UDS TesterPresent to {self.ecu_ip}:{self.ecu_port} "
            f"payload={heartbeat_payload.hex()}"
        )

        t_start = time.monotonic()
        response = self.eth.send_and_receive(
            ip=self.ecu_ip,
            port=self.ecu_port,
            payload=heartbeat_payload,
            timeout=self.cfg["ethernet"].get("response_timeout_ms", 500) / 1000.0
        )
        latency_ms = (time.monotonic() - t_start) * 1000

        if response is None:
            self._heartbeat_result = {
                "success": False,
                "response_code": None,
                "controller_state": "NO_RESPONSE",
                "latency_ms": latency_ms
            }
            rf_logger.warn(
                f"Heartbeat: no response from {self.ecu_ip} "
                f"(latency={latency_ms:.1f}ms)"
            )
            return

        # Parse UDS positive response: 0x7E = positive response to TesterPresent
        response_code = response[1] if len(response) > 1 else 0x00
        is_positive = (response_code == 0x7E)

        self._heartbeat_result = {
            "success": is_positive,
            "response_code": response_code,
            "controller_state": "READY" if is_positive else "FAULTED",
            "latency_ms": latency_ms
        }
        rf_logger.info(
            f"Heartbeat: code=0x{response_code:02X} "
            f"state={self._heartbeat_result['controller_state']} "
            f"latency={latency_ms:.1f}ms"
        )

    @keyword("I run the full bench health check")
    def i_run_the_full_bench_health_check(self):
        """
        Runs all three layers in sequence. Stops at the first failure.
        Stores individual layer results and overall status.
        """
        rf_logger.info("=== Full bench health check starting ===")

        # Layer 1
        self.i_ping_the_controller_at_the_configured_ip_address()
        if not self._ping_result:
            self._bench_status = self.STATUS_DOWN
            rf_logger.warn("Bench health: FAILED at Layer 1 (ping)")
            return

        # Layer 2
        self.i_attempt_a_tcp_connection_to_the_controller_diagnostic_port()
        if not self._port_result:
            self._bench_status = self.STATUS_DEGRADED
            rf_logger.warn("Bench health: FAILED at Layer 2 (port)")
            return

        # Layer 3
        self.i_send_an_ethernet_diagnostic_heartbeat_request()
        if not self._heartbeat_result or not self._heartbeat_result["success"]:
            self._bench_status = self.STATUS_DEGRADED
            rf_logger.warn("Bench health: FAILED at Layer 3 (heartbeat)")
            return

        self._bench_status = self.STATUS_READY
        rf_logger.info("Bench health: ALL LAYERS GREEN — bench is READY")

    # ── Then steps ───────────────────────────────────────────────────────

    @keyword("the controller should respond to ping within 2 seconds")
    def the_controller_should_respond_to_ping_within_2_seconds(self):
        if self._ping_result is None:
            raise AssertionError("Ping was not executed — check the When step ran")
        if not self._ping_result:
            raise AssertionError(
                f"Layer 1 FAILED: No ping reply from {self.ecu_ip}. "
                f"Check: cable connected? Switch port up? Controller powered on? "
                f"Controller IP set to {self.ecu_ip}?"
            )
        rf_logger.info(f"Layer 1 PASSED: {self.ecu_ip} responds to ping")

    @keyword("the port should accept the connection within 3 seconds")
    def the_port_should_accept_the_connection_within_3_seconds(self):
        if self._port_result is None:
            raise AssertionError("TCP connect was not executed — check the When step ran")
        if not self._port_result:
            raise AssertionError(
                f"Layer 2 FAILED: TCP port {self.ecu_port} refused connection at {self.ecu_ip}. "
                f"Check: is the controller's diagnostic stack running? "
                f"Is port {self.ecu_port} correct in your config?"
            )
        rf_logger.info(f"Layer 2 PASSED: {self.ecu_ip}:{self.ecu_port} accepts connections")

    @keyword("the controller should respond within the configured timeout")
    def the_controller_should_respond_within_the_configured_timeout(self):
        if not self._heartbeat_result:
            raise AssertionError("Heartbeat request was not executed — check the When step ran")
        if not self._heartbeat_result["success"]:
            state = self._heartbeat_result.get("controller_state", "UNKNOWN")
            code  = self._heartbeat_result.get("response_code")
            code_str = f"0x{code:02X}" if code is not None else "None"
            raise AssertionError(
                f"Layer 3 FAILED: Controller heartbeat failed. "
                f"State={state}, Response code={code_str}. "
                f"Controller may be in fault state or wrong diagnostic session."
            )
        rf_logger.info(
            f"Layer 3 PASSED: Controller responded in "
            f"{self._heartbeat_result['latency_ms']:.1f}ms"
        )

    @keyword("the response should indicate the controller is in a ready state")
    def the_response_should_indicate_the_controller_is_in_a_ready_state(self):
        if not self._heartbeat_result:
            raise AssertionError("No heartbeat result available")
        state = self._heartbeat_result.get("controller_state", "UNKNOWN")
        if state != "READY":
            raise AssertionError(
                f"Controller is not in READY state. Current state: {state}. "
                f"Check controller fault codes before running ECU tests."
            )
        rf_logger.info(f"Controller state: {state} — cleared to run tests")

    @keyword("all three connectivity layers should be healthy")
    def all_three_connectivity_layers_should_be_healthy(self):
        failures = []
        if not self._ping_result:
            failures.append("Layer 1 (ping) FAILED")
        if not self._port_result:
            failures.append("Layer 2 (TCP port) FAILED")
        if not self._heartbeat_result or not self._heartbeat_result["success"]:
            failures.append("Layer 3 (heartbeat) FAILED")
        if failures:
            raise AssertionError(
                "Bench health check: not all layers healthy.\n" +
                "\n".join(f"  ✗ {f}" for f in failures)
            )
        rf_logger.info("All three layers: ✓ ✓ ✓")

    @keyword("the bench status should be reported as READY")
    def the_bench_status_should_be_reported_as_ready(self):
        if self._bench_status != self.STATUS_READY:
            raise AssertionError(
                f"Bench status is {self._bench_status}, expected {self.STATUS_READY}. "
                f"Run bench health check suite and fix all failing layers first."
            )
        rf_logger.info(f"Bench status: {self._bench_status}")
```

---

### 8.4 The Ethernet Stack (HAL Layer)

The step definitions call `self.eth.send_and_receive()`.
Here is the HAL component that provides that method:

```python
# framework/hal/net_interface.py
"""
HAL Component: NetInterface
Layer: Hardware Abstraction (Layer 4)

Raw UDP/TCP socket communication to the controller over Ethernet.
Used by EthStack (domain layer) for all Ethernet-over-IP diagnostics.
stub_mode=True: no hardware needed, all sends are no-ops.
"""

import socket
import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)


class NetInterface:
    """
    Thread-safe wrapper for UDP/TCP socket communication.
    Used for DoIP (Diagnostics over IP) and raw Ethernet diagnostics.
    """

    def __init__(self, interface: str, stub_mode: bool = True):
        self.interface = interface
        self.stub_mode = stub_mode
        self._lock = threading.Lock()

    def send_and_receive(
        self,
        ip: str,
        port: int,
        payload: bytes,
        timeout: float = 0.5,
        protocol: str = "udp"
    ) -> Optional[bytes]:
        """
        Send payload to ip:port and wait for a response.
        Returns response bytes, or None on timeout/error.

        protocol: "udp" for DoIP, "tcp" for UDS-over-TCP
        """
        if self.stub_mode:
            logger.debug(
                f"[STUB] send_and_receive to {ip}:{port} "
                f"payload={payload.hex()} — returning None"
            )
            return None

        with self._lock:
            try:
                if protocol == "udp":
                    return self._udp_send_receive(ip, port, payload, timeout)
                else:
                    return self._tcp_send_receive(ip, port, payload, timeout)
            except Exception as e:
                logger.error(f"NetInterface.send_and_receive() error: {e}")
                return None

    def _udp_send_receive(
        self, ip: str, port: int, payload: bytes, timeout: float
    ) -> Optional[bytes]:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(timeout)
        try:
            sock.sendto(payload, (ip, port))
            logger.debug(f"UDP TX → {ip}:{port}  {payload.hex()}")
            data, _ = sock.recvfrom(4096)
            logger.debug(f"UDP RX ← {ip}:{port}  {data.hex()}")
            return data
        except socket.timeout:
            logger.warning(f"UDP timeout waiting for reply from {ip}:{port}")
            return None
        finally:
            sock.close()

    def _tcp_send_receive(
        self, ip: str, port: int, payload: bytes, timeout: float
    ) -> Optional[bytes]:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            sock.connect((ip, port))
            sock.sendall(payload)
            logger.debug(f"TCP TX → {ip}:{port}  {payload.hex()}")
            data = sock.recv(4096)
            logger.debug(f"TCP RX ← {ip}:{port}  {data.hex()}")
            return data
        except (socket.timeout, ConnectionRefusedError) as e:
            logger.warning(f"TCP error from {ip}:{port}: {e}")
            return None
        finally:
            sock.close()
```

---

### 8.5 Sequence Diagram — Full Bench Health Check

```
Test Engineer          Robot Framework        BenchHealthSteps     Controller
     │                       │                      │                   │
     │  ./run.sh             │                      │                   │
     │──────────────────────►│                      │                   │
     │                       │  Suite Setup         │                   │
     │                       │─────────────────────►│                   │
     │                       │  power_on()          │                   │
     │                       │                      │                   │
     │                       │  [Test 1: ping]      │                   │
     │                       │─────────────────────►│                   │
     │                       │  ping 192.168.1.100  │                   │
     │                       │                      │──── ICMP echo ───►│
     │                       │                      │◄─── ICMP reply ───│
     │                       │  PASSED              │                   │
     │                       │◄─────────────────────│                   │
     │                       │                      │                   │
     │                       │  [Test 2: TCP port]  │                   │
     │                       │─────────────────────►│                   │
     │                       │  connect :13400      │                   │
     │                       │                      │──── TCP SYN ─────►│
     │                       │                      │◄─── TCP SYN-ACK ──│
     │                       │                      │──── TCP ACK ─────►│
     │                       │  PASSED              │                   │
     │                       │◄─────────────────────│                   │
     │                       │                      │                   │
     │                       │  [Test 3: heartbeat] │                   │
     │                       │─────────────────────►│                   │
     │                       │  TesterPresent 0x3E  │                   │
     │                       │                      │── UDP 0x3E 0x00 ─►│
     │                       │                      │◄─ UDP 0x7E 0x00 ──│
     │                       │  PASSED              │                   │
     │                       │◄─────────────────────│                   │
     │                       │                      │                   │
     │  report.html          │  Suite Teardown      │                   │
     │◄──────────────────────│─────────────────────►│                   │
     │  BENCH READY ✓        │  power_off()         │                   │
```

---

### 8.6 Using the Health Check as a Suite Gate

Add the bench health check as a dependency before any ECU test suite.
If the bench is not healthy, ECU tests do not run — which prevents
misleading failures caused by infrastructure problems.

```bash
# In run.sh — run health check first, then ECU tests
# Health check uses --tag bench-health (fast)
# ECU tests only run if health check passes

python -m robot \
    --variable RUN_ID:"${RUN_ID}" \
    --variable CONFIG_FILE:"${CONFIG_PATH}" \
    --outputdir "${RUN_DIR}" \
    --include bench-health \
    generated/suites/bench_health.robot

HEALTH_EXIT=${PIPESTATUS[0]}

if [[ $HEALTH_EXIT -ne 0 ]]; then
    echo "════════════════════════════════════════"
    echo "  BENCH HEALTH CHECK FAILED"
    echo "  ECU tests will NOT run."
    echo "  Fix the bench before retrying."
    echo "  Details: ${RUN_DIR}/report.html"
    echo "════════════════════════════════════════"
    exit $HEALTH_EXIT
fi

# Bench is healthy — run ECU tests
python -m robot \
    --variable RUN_ID:"${RUN_ID}" \
    --variable CONFIG_FILE:"${CONFIG_PATH}" \
    --outputdir "${RUN_DIR}" \
    ${TAG_ARGS} \
    generated/suites/
```

---

### 8.7 Config — Ethernet Heartbeat Parameters

```yaml
# user_inputs/config/ecu/ecu_default.yaml  (Ethernet section)

ethernet:
  interface: "ens33"          # Ubuntu VM's physical Ethernet NIC
  ecu_ip: "192.168.1.100"     # Controller's static IP
  ecu_port: 13400             # DoIP port (standard for UDS-over-Ethernet)
  protocol: "udp"             # "udp" for DoIP, "tcp" for UDS-over-TCP
  stub_mode: false            # false = real hardware; true = no hardware needed

  # Heartbeat / TesterPresent settings
  heartbeat:
    service_id: 0x3E          # UDS TesterPresent service ID
    subfunction: 0x00         # 0x00 = respond; 0x80 = suppress response
    interval_ms: 2000         # Send every 2 seconds over Ethernet
                              # (Ethernet sessions typically 5-10s timeout;
                              #  2s gives comfortable margin)
    response_timeout_ms: 500  # Wait up to 500ms for a reply
```

---

### 8.8 Diagnostics — When The Bench Is Not Up

When a test fails, the error message tells you exactly which layer broke:

```
Layer 1 FAILED: No ping reply from 192.168.1.100.
Check: cable connected? Switch port up? Controller powered on?
       Controller IP set to 192.168.1.100?

→ Fix: check the physical cable, check the switch port LED,
       verify the controller has 192.168.1.100 configured.

───────────────────────────────────────────────────────────

Layer 2 FAILED: TCP port 13400 refused connection at 192.168.1.100.
Check: is the controller's diagnostic stack running?
       Is port 13400 correct in your config?

→ Fix: the controller is pingable but its diagnostic application
       hasn't started. Check controller boot sequence.
       Check whether the port number is correct for your controller.

───────────────────────────────────────────────────────────

Layer 3 FAILED: Controller heartbeat failed.
State=FAULTED, Response code=0x7F.

→ Fix: 0x7F is a UDS Negative Response Code (NRC).
       The controller is alive but is rejecting the TesterPresent.
       Common reasons: wrong diagnostic session, security access needed,
       wrong UDS service ID for this controller.
       Check the controller's UDS specification.
```

---

## Quick Reference Card

```
BENCH SETUP CHECKLIST
═════════════════════════════════════════════════════════════
□ All devices have static IPs in 192.168.1.x range
□ Subnet mask 255.255.255.0 (/24) on every device
□ All devices connected to Cisco switch (not directly to each other)
□ VMware set to BRIDGED mode (not NAT, not Host-Only)
□ VMware bridged to physical Ethernet adapter (not Wi-Fi)
□ Ubuntu VM can ping Windows laptop: ping 192.168.1.10
□ Ubuntu VM can ping controller:     ping 192.168.1.100
□ Bench health check passes:         ./run.sh --tags bench-health

WHEN SOMETHING DOESN'T WORK
═════════════════════════════════════════════════════════════
1. Start with ping. If ping fails, everything else will fail.
2. ping 192.168.1.1  → Is the switch up?
3. ping 192.168.1.10 → Is the Windows laptop reachable?
4. ping 192.168.1.100→ Is the controller reachable?
5. If ping works but tests fail → run bench health check suite
6. Check run.log for the exact error line (search for ERROR)

ADDING A NEW CONTROLLER
═════════════════════════════════════════════════════════════
1. Assign it a static IP: 192.168.1.101, .102, etc.
2. Plug it into any free switch port.
3. Create: user_inputs/config/<ecu_type>/<variant>.yaml
4. Run:    ./run.sh --ecu <ecu_type> --config <variant>.yaml
```
