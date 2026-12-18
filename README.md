# Rattle workshop

A container setup for building the Rattle compiler once and then writing Rattle programs, with Claude Code inside the container to help.

Builds Anthropic's open-source Rattle compiler. This project is not made by, affiliated with, or endorsed by Anthropic.

**Read this first:**

- Rattle is a research preview that is no longer maintained. Expect rough edges.
- This is a learning workshop, not a security tool. Nothing here protects real secrets or real systems.

## What you need

- Linux on x86-64 with AVX2 (Rattle's requirement).
- Docker (run as root, the usual setup), or Podman with a `docker` command. Rootless Podman works: the scripts notice it and map your user ID correctly. Rootless Docker is untested: files written in `projects/` may end up owned by a different user.
- About 16 GB of memory. The build is capped at 12 GB by default.
- At least 25 GB of free disk where Docker keeps its data. One full build used about 20 GB: 18.9 GB in the `rattle-toolchain` volume and 1.1 GB for the image. Rattle's full test suite needs about 100 GB, and this workshop does not run it.
- Network access during the build.

Nothing is installed on your computer outside Docker. The only folder shared with the container is `projects/`.

## What is pinned

So that the build comes out the same for everyone:

| Piece | Pinned to |
|---|---|
| Rattle | commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` of https://github.com/anthropics/rattle |
| Base image | `ubuntu:24.04` at digest `sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18` |
| Ubuntu packages | the Ubuntu snapshot archive of 2026-12-18, except the first `ca-certificates`, which is needed to reach the snapshot |
| rustup | 1.29.4, checked by SHA-256 |
| Rust toolchain | `nightly-2026-08-15`, named by Rattle's own `antt/rust-toolchain.toml` |
| Bazelisk | v1.31.0, checked by SHA-256. Rattle's `.bazelversion` then picks Bazel 9.3.1 |
| Claude Code | 2.1.345, from Anthropic's official installer. The installer script itself is not checksummed, and Claude Code updates itself after install |

## The steps

Run these from this folder.

1. `./build-image.sh` builds the image, a few minutes.
2. `./setup.sh` clones Rattle at the pinned commit and installs its two Agent Skills (`rattle` and `antt`) for Claude Code.
3. `./start-build.sh` starts the compiler build in the background. With the default settings it took 3 hours 2 minutes on a 24-thread desktop, about three quarters of it in Stage 1. NOTES.md has the time of each stage. The log can be quiet for a long time. That is normal.
4. `./status.sh` shows progress at any time. The build is done when it says `Result: SUCCESS` and `Compiler: built`. The log then includes `Stages 4 and 5 are equal`.
5. `./workshop.sh` opens a shell in the workshop once the build is done. Type `claude` there and run `/login` the first time. That login is separate from any Claude login on your computer and is kept in the `rattle-home` volume.

To stop the build: `docker stop rattle-bootstrap`. To start it over: `./start-build.sh`. A restart repeats the whole build, because Rattle's bootstrap clears its stages first, though the Rust download and some Cargo work are reused.

## Worked examples

`projects/` holds two small demos built in this workshop. Each tool is built twice, once in Python with tests and once in Rattle with a proof:

- **Blackout** blacks out passwords in text.
- **Base64** turns bytes into text and back, with three promises a person can read in English, and measured speed against Go and Python.

[projects/README.md](projects/README.md) compares them in plain English. An AI agent wrote the code and proofs. These are learning demos, not security tools.

## Memory settings

Three settings in `config.sh` control memory. Override them on the command line, for example `RATTLE_MEMORY=28g RATTLE_JOBS=6 RATTLE_CPUS=12 ./start-build.sh`.

- `RATTLE_MEMORY` (default `12g`): the hard cap for every workshop container. Swap is capped at the same value.
- `RATTLE_JOBS` (default `2`): parallel jobs in build stage 1. Use the cap in GB divided by 4.3, rounded down. Always set it: see NOTES.md for why the automatic value is wrong in a container.
- `RATTLE_CPUS` (default `6`): CPUs the build may use. Later stages run one job per CPU, so more CPUs need more memory.

## Where things live

| What | Where |
|---|---|
| Your Rattle work | `projects/` here, which is `/work` in the container |
| Rattle source, the built compiler, Rust, Cargo and Bazel caches, the build log | Docker volume `rattle-toolchain` (the compiler is `src/rattle/rattle/build/rattle`, the log is `logs/bootstrap.log`) |
| The container user's home, including Claude Code's login and the skills | Docker volume `rattle-home` |

## Removing everything

```
docker rm -f rattle-bootstrap
docker volume rm rattle-toolchain rattle-home
docker image rm rattle-workshop:local
```

Then delete this folder. Copy anything you want to keep out of `projects/` first.

## Sharing

Share the recipe, not the results: never publish a built compiler or a built image. NOTES.md records every problem met while setting this up and how it was fixed.

This workshop's own files are under the Apache License 2.0 (see LICENSE). Rattle is licensed under Apache 2.0 by its authors. This workshop only downloads it.
