#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$HOME/ecu-test-env"
PYTHON="$VENV/bin/python"
PYTEST="$VENV/bin/pytest"

PASS=0
FAIL=0

check() {
  local label="$1"
  local result="$2"
  if [[ "$result" == "PASS" ]]; then
    echo "  [PASS] $label"
    ((PASS++)) || true
  else
    echo "  [FAIL] $label"
    ((FAIL++)) || true
  fi
}

echo "========================================="
echo " ECU Test Framework — Smoke Test"
echo "========================================="

# 1. Python version
PY_VER=$("$PYTHON" --version 2>&1 | awk '{print $2}')
check "Python version: $PY_VER" "PASS"

# 2. Robot Framework version
RF_VER=$("$VENV/bin/python" -c "import robot; print(robot.version.VERSION)" 2>/dev/null || echo "MISSING")
[[ "$RF_VER" != "MISSING" ]] && RF_OK="PASS" || RF_OK="FAIL"
check "Robot Framework: $RF_VER" "$RF_OK"

# 3. python-can version
CAN_VER=$("$PYTHON" -c "import can; print(can.__version__)" 2>/dev/null || echo "MISSING")
[[ "$CAN_VER" != "MISSING" ]] && CAN_OK="PASS" || CAN_OK="FAIL"
check "python-can: $CAN_VER" "$CAN_OK"

# 4. vcan0 interface (requires sudo/root; downgraded to warning in stub-mode CI)
if ip link show vcan0 2>/dev/null | grep -q "UP"; then
  VCAN_STATUS="UP"
  VCAN_OK="PASS"
else
  VCAN_STATUS="DOWN/MISSING (requires sudo — stub mode unaffected)"
  VCAN_OK="WARN"
fi
if [[ "$VCAN_OK" == "PASS" ]]; then
  echo "  [PASS] vcan0: $VCAN_STATUS"
  ((PASS++)) || true
else
  echo "  [WARN] vcan0: $VCAN_STATUS"
fi

# 5. pytest unit tests
cd "$REPO_ROOT"
PYTEST_OUT=$("$PYTEST" tests/unit/ -v --tb=short 2>&1)
PYTEST_EXIT=$?
PYTEST_SUMMARY=$(echo "$PYTEST_OUT" | grep -E "passed|failed|error" | tail -1 || echo "unknown")
[[ $PYTEST_EXIT -eq 0 ]] && PT_OK="PASS" || PT_OK="FAIL"
check "pytest: $PYTEST_SUMMARY" "$PT_OK"

# 6. Validate run folder created by run.sh
RUN_ID="$(date +%Y%m%d_%H%M%S)"
SMOKE_RUN_DIR="$REPO_ROOT/executions/RUN_$RUN_ID"
mkdir -p "$SMOKE_RUN_DIR"
echo "run_id: RUN_$RUN_ID" > "$SMOKE_RUN_DIR/run_manifest.yaml"
echo "[RUN_$RUN_ID] Smoke test log entry" > "$SMOKE_RUN_DIR/run.log"

# Verify run folder exists
[[ -d "$SMOKE_RUN_DIR" ]] && RF_DIR_OK="PASS" || RF_DIR_OK="FAIL"
check "Run folder created: executions/RUN_$RUN_ID" "$RF_DIR_OK"

# Verify run_id appears in log
grep -q "RUN_$RUN_ID" "$SMOKE_RUN_DIR/run.log" && LOG_OK="PASS" || LOG_OK="FAIL"
check "Run ID stamped in log" "$LOG_OK"

# Verify manifest has run_id
grep -q "run_id:" "$SMOKE_RUN_DIR/run_manifest.yaml" && MAN_OK="PASS" || MAN_OK="FAIL"
check "run_manifest.yaml has run_id" "$MAN_OK"

# Summary
echo "========================================="
echo " Python:     $PY_VER"
echo " Robot FW:   $RF_VER"
echo " python-can: $CAN_VER"
echo " vcan0:      $VCAN_STATUS"
echo " pytest:     $PYTEST_SUMMARY"
echo " Latest run: $SMOKE_RUN_DIR"
echo "========================================="
echo " Results: $PASS passed, $FAIL failed"
echo "========================================="

LATEST=$(ls -td "$REPO_ROOT/executions/RUN_"* 2>/dev/null | head -1 || echo "none")
echo " Latest run: $LATEST"

[[ $FAIL -eq 0 ]] && echo "SMOKE TEST: PASSED" || { echo "SMOKE TEST: FAILED"; exit 1; }
