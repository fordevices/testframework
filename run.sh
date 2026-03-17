#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$HOME/ecu-test-env"
PYTHON="$VENV/bin/python"
ROBOT="$VENV/bin/robot"

ECU_TYPE="ecu"
CONFIG_FILE="ecu_stub.yaml"
TAGS=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ecu)    ECU_TYPE="$2"; shift 2 ;;
    --config) CONFIG_FILE="$2"; shift 2 ;;
    --tags)   TAGS="$2"; shift 2 ;;
    *)        echo "Unknown arg: $1"; exit 1 ;;
  esac
done

RUN_ID="$(date +%Y%m%d_%H%M%S)"
RUN_DIR="$REPO_ROOT/executions/RUN_$RUN_ID"
mkdir -p "$RUN_DIR"

echo "run_id: RUN_$RUN_ID"           > "$RUN_DIR/run_manifest.yaml"
echo "ecu_type: $ECU_TYPE"          >> "$RUN_DIR/run_manifest.yaml"
echo "config: $CONFIG_FILE"         >> "$RUN_DIR/run_manifest.yaml"
echo "timestamp: $(date -Iseconds)" >> "$RUN_DIR/run_manifest.yaml"
[[ -n "$TAGS" ]] && echo "tags: $TAGS" >> "$RUN_DIR/run_manifest.yaml"

echo "[RUN_$RUN_ID] Starting Robot Framework run (ecu=$ECU_TYPE config=$CONFIG_FILE tags=${TAGS:-<none>})..."

# Select suite: prefer ECU-specific suite, fall back to ecu_version.robot
SUITE_FILE="$REPO_ROOT/generated/suites/${ECU_TYPE}_diagnostics.robot"
if [[ ! -f "$SUITE_FILE" ]]; then
  SUITE_FILE="$REPO_ROOT/generated/suites/ecu_version.robot"
fi

TAG_ARGS=()
[[ -n "$TAGS" ]] && TAG_ARGS=(--include "$TAGS")

cd "$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}"
"$ROBOT" \
  --outputdir "$RUN_DIR" \
  --variable ECU_TYPE:"$ECU_TYPE" \
  --variable CONFIG_FILE:"user_inputs/config/$ECU_TYPE/$CONFIG_FILE" \
  --variable RUN_ID:"RUN_$RUN_ID" \
  "${TAG_ARGS[@]}" \
  "$SUITE_FILE" \
  2>&1 | tee -a "$RUN_DIR/run.log"

echo "[RUN_$RUN_ID] Run complete. Results: $RUN_DIR"
