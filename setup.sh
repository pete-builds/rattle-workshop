#!/usr/bin/env bash
# One time: clones Rattle at the pinned commit into the rattle-toolchain volume
# and installs its Agent Skills for Claude Code in the rattle-home volume.
set -euo pipefail
source "$(dirname "$0")/config.sh"

"$ENGINE" run --rm "${run_args[@]}" "$RATTLE_IMAGE" rattle-setup
