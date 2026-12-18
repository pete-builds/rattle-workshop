#!/usr/bin/env bash
# One time: starts the compiler build in the background, in a container named rattle-bootstrap.
# It keeps running after you close the terminal. It takes many hours.
set -euo pipefail
source "$(dirname "$0")/config.sh"

if bootstrap_running; then
  echo "The build is already running. Check it with ./status.sh" >&2
  exit 1
fi
# A finished or failed run leaves its container behind, so its exit code can be read. Clear it.
"$ENGINE" rm rattle-bootstrap >/dev/null 2>&1 || true

"$ENGINE" run -d --name rattle-bootstrap --restart no "${run_args[@]}" "$RATTLE_IMAGE" rattle-bootstrap
echo "Build started: memory cap $RATTLE_MEMORY, JOBS=$RATTLE_JOBS, CPUs=$RATTLE_CPUS. Check it with ./status.sh"
