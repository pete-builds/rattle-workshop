#!/usr/bin/env bash
# Shows whether the build is running, how it ended, and the last lines of its log.
# Pass a number to see more lines, for example: ./status.sh 50
set -euo pipefail
source "$(dirname "$0")/config.sh"

state=$("$ENGINE" container inspect -f '{{.State.Status}} (exit code {{.State.ExitCode}})' rattle-bootstrap 2>/dev/null ||
  echo "no build container")
echo "Build container: $state"
"$ENGINE" run --rm "${run_args[@]}" "$RATTLE_IMAGE" rattle-status "${1:-15}"
