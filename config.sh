#!/usr/bin/env bash
# Shared settings for the workshop scripts. The other scripts source this file.
# Override any setting from the environment, for example: RATTLE_MEMORY=28g RATTLE_JOBS=6 ./start-build.sh
# shellcheck disable=SC2034  # the scripts that source this file use these variables

# Memory cap for every workshop container. Swap is capped at the same value, so the container gets no swap.
RATTLE_MEMORY=${RATTLE_MEMORY:-12g}
# Parallel compile jobs in build stage 1. Rule: memory cap in GB divided by 4.3, rounded down.
RATTLE_JOBS=${RATTLE_JOBS:-2}
# CPUs the build may use. Later stages run one job per CPU, so more CPUs need more memory.
RATTLE_CPUS=${RATTLE_CPUS:-6}

RATTLE_IMAGE=${RATTLE_IMAGE:-rattle-workshop:local}
RATTLE_REPO=${RATTLE_REPO:-https://github.com/anthropics/rattle}
# The exact Rattle commit this workshop was built and tested against.
RATTLE_COMMIT=${RATTLE_COMMIT:-3237c1496bb7566637d2bacf51c67d8c984d4e56}

# "docker", or "podman" if you have no docker command.
ENGINE=${ENGINE:-docker}

workshop_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

run_args=(
  --memory "$RATTLE_MEMORY" --memory-swap "$RATTLE_MEMORY"
  -v rattle-toolchain:/toolchain
  -v rattle-home:/home/rattle
  -e JOBS="$RATTLE_JOBS" -e RATTLE_CPUS="$RATTLE_CPUS"
  -e RATTLE_REPO="$RATTLE_REPO" -e RATTLE_COMMIT="$RATTLE_COMMIT"
)

# Rootless Podman (sometimes installed as "docker") maps your UID to root inside the container.
# keep-id maps it to the same UID instead, so files you make in projects/ stay yours.
if "$ENGINE" info --format '{{.Host.Security.Rootless}}' 2>/dev/null | grep -qx true; then
  run_args+=(--userns=keep-id)
fi

bootstrap_running() {
  [ "$("$ENGINE" container inspect -f '{{.State.Running}}' rattle-bootstrap 2>/dev/null)" = true ]
}
