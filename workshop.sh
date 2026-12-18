#!/usr/bin/env bash
# Opens the workshop for daily work: a shell in /work, which is the projects/ folder here.
# Run Claude Code inside it with: claude
# Pass a command to run it instead of a shell, for example: ./workshop.sh claude
set -euo pipefail
source "$(dirname "$0")/config.sh"

if bootstrap_running; then
  echo "The compiler build is still running, and the workshop would compete with it for memory." >&2
  echo "Check it with ./status.sh, or stop it with: $ENGINE stop rattle-bootstrap" >&2
  exit 1
fi

mkdir -p "$workshop_dir/projects"
exec "$ENGINE" run --rm -it --name rattle-workshop --hostname rattle-workshop "${run_args[@]}" \
  -v "$workshop_dir/projects:/work" -w /work "$RATTLE_IMAGE" "${@:-bash}"
