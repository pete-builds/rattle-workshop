#!/usr/bin/env bash
# Builds the workshop image. Your own user and group IDs go in, so files in projects/ stay yours.
set -euo pipefail
source "$(dirname "$0")/config.sh"

"$ENGINE" build \
  --build-arg USER_UID="$(id -u)" --build-arg USER_GID="$(id -g)" \
  -t "$RATTLE_IMAGE" "$workshop_dir"
