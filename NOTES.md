# Notes

Every problem met while setting up this workshop, and how it was fixed. Newest at the bottom.

## 1. The container sees the host's memory, not its cap

Rattle's build picks how many jobs to run in stage 1 from `/proc/meminfo`, at about 4.3 GB per job. Inside a container, `/proc/meminfo` shows the whole computer's memory and ignores the container's cap. Checked here: with a 12 GB cap, the container still reported 16 GB in `/proc/meminfo`.

So the build would plan for more jobs than the cap allows, and the kernel would kill jobs part way through.

**Fix:** always set `JOBS` yourself: the cap in GB divided by 4.3, rounded down. The scripts pass `RATTLE_JOBS` from `config.sh`, and the build refuses to start without it.

## 2. JOBS only limits stage 1

Reading `rattle/bootstrap/steps.sh` showed that `JOBS` is used only in stage 1. Stages 3, 4 and 5 run one optimizer job per CPU, counted with `nproc`. In a container `nproc` also reports every CPU on the computer (24 on the machine this was set up on). With a 12 GB cap, 24 parallel jobs would have half a gigabyte each.

**Fix:** the build runs under `taskset`, which limits the CPUs that `nproc` reports. `RATTLE_CPUS` (default 6) sets how many. Docker's own `--cpuset-cpus` would do the same, but rootless Podman often cannot use it, and `taskset` works on both.

Stage 2 starts a compile for each part of the compiler as soon as the parts below it are ready, and that is not limited by either setting. If the build is killed with exit code 137 (out of memory), raise `RATTLE_MEMORY` or lower `RATTLE_CPUS` and start it again.

## 3. A 16 GB computer cannot give the build 14 GB

The first plan was a 14 GB cap with 3 jobs. On a computer with 16 GB in total, with a desktop and browsers using about 7 GB at setup time, a 14 GB build would run the whole computer out of memory before the container reached its own cap. The kernel would then kill whatever it chose, which might be the desktop.

**Fix:** the default cap is 12 GB with 2 jobs and 6 CPUs. Closing browsers while the build runs leaves it more room: during the actual run, with browsers closed, the rest of the computer used about 3.5 to 4.5 GB. On a 32 GB computer, use something like `RATTLE_MEMORY=28g RATTLE_JOBS=6 RATTLE_CPUS=12`.

## 4. "docker" may really be rootless Podman

On some Linux systems the `docker` command is Podman running without root. Rootless Podman maps your user to root inside the container, and the container's own users to unrelated IDs on the host. Files the container user wrote in `projects/` would then belong to a stranger on the host.

**Fix:** `config.sh` asks the engine whether it is rootless Podman and, if so, adds `--userns=keep-id`, which maps your user to the same ID inside the container. The image's user is built with your IDs (`build-image.sh` passes them in).

## 5. Ubuntu's image already has a user with ID 1000

The `ubuntu:24.04` image ships a user named `ubuntu` with ID 1000, the same as most people's own user.

**Fix:** the Dockerfile deletes it before creating the workshop user. If your group ID already exists in the image (for example 100, `users`), it is reused.

## 6. The apt snapshot pin failed without a warning

The Dockerfile pins Ubuntu packages to a dated snapshot of the archive. The first build looked fine but had quietly ignored the snapshot: the server needs HTTPS, the base image has no CA certificates, so apt skipped it and installed today's packages from the live archive.

**Fix:** install `ca-certificates` first, then switch to the snapshot, and tell apt to treat any failed download as an error. The build log now shows packages coming from `snapshot.ubuntu.com`.

## 7. Volumes hide later changes to the image

Docker fills an empty named volume from the image the first time it is mounted. After that, the volume wins. So a change to the image's home folder or `/toolchain` does not reach volumes that already exist.

**What it means:** to pick up a new Claude Code or rustup from a rebuilt image, either update inside the workshop or remove the volume (and repeat the steps). The in-container scripts in `in-container/` are not affected: they live in `/usr/local/bin`, outside the volumes, so a rebuild updates them.

## 8. rustup checks for its own updates

When the build installed Rust, rustup checked whether a newer rustup existed. It found none this time, but it could update itself later and drift from the pinned version.

**Fix:** `setup.sh` now turns that off with `rustup set auto-self-update disable`. This was added after the first build had started, so it takes effect after the image is rebuilt and `setup.sh` runs again.

## Timings

Measured on a 24-thread desktop with the default settings (12 GB cap, 2 jobs, 6 CPUs).

- Installing the Rust toolchain: under a minute.
- Stage 0 (Cargo builds AnTT): 9 minutes, peaking near 5 GB.
- Stage 1 (AnTT builds a first, slow compiler): 2 hours 21 minutes, peaking near 4 GB. It translates the compiler in 2,679 batches, surveys what the program needs in rounds until a round finds nothing new, then generates code. Near its end it prints that 11 functions aren't compiled. Rattle's README calls that note harmless.
- Stage 2 (the first compiler builds the whole compiler, 209 parts in order): 23 minutes. The log names each part as it starts, which is the best progress counter.
- Memory peak: 11.2 GB of the 12 GB cap, read from the container's `memory.peak` during Stage 2 and again at the end of Stage 3 (unchanged). It was not read during Stages 4 and 5, which were over in minutes. Careful: `memory.peak` includes the file cache, which grows to fill whatever room the cap leaves, so this is not what the build strictly needs. The memory the build itself held, seen in `docker stats`, never went above about 5 GB in the checks made. A smaller cap may work, but it has not been tested.
- Stage 3 (a dev build of the compiler, which the Stage 2 compiler builds): 4.5 minutes. The compiler that Stage 2 made is fast.
- Stage 4 (the same at full optimization, O3): 2.5 minutes. It prints many lines starting `note:` about calls the optimizer leaves alone. They are information, not errors.
- Stage 5 (Stage 4 again, built by Stage 4's compiler): 1.5 minutes, then the check that Stages 4 and 5 are equal, byte for byte. They were.
- **Total: 3 hours 2 minutes.** Nearly all of it is Stage 1. Once the first fast compiler exists (end of Stage 2), each later stage takes minutes.

After the build, Rattle's own first example passed: `echo hello | bazel run //tests/programs/cat`, run from `rattle/` inside the workshop, proved the program and printed `hello`. It took 3 minutes, which included downloading Bazel 9.3.1 and checking Rattle's standard library on first use.

The compiler built from the pinned commit had this SHA-256: `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. If your build prints a different one, the build was not identical to this one.

An early guess of 10 to 16 hours, scaled from Rattle's quoted 4 to 6 hours on a bigger machine, was far too pessimistic. Stage 1 runs JOBS jobs at a time, and with JOBS=2 it used about two CPUs throughout. The later stages are fast.

## 9. AnTT can write a byte as a letter

The first demo's rule spells its labels as byte numbers (112 is `p`), so a reader needs a number table. AnTT also accepts byte literals as in Rust: `b'A'` is 65, `b'='` is 61. The Base64 rule uses them, and reads as letters.

## 10. `data` is a reserved word in AnTT

A contract clause such as `(data : List ℕ) → ...` is refused: `data` declares a type in AnTT. A function parameter called `data` is fine, since the clause sees it as `data.now`. Pick another name for a variable you bind inside a clause.

## 11. A loop is named after the first variable in its condition

`while data.len() - i >= 3` makes a loop called `loop-data`, not `loop-i`. A label, `'groups: while ...`, gives it a name you choose.

## 12. A refusal is not always an open goal

Removing a branch from the code removes the goals for it, so the hand-written answers no longer fit, and Rattle refuses with "no such goal" instead of "goals that its tactic doesn't prove". That is still Rattle refusing, but it does not by itself show the broken code is wrong. `check_proof_bites.sh` therefore also builds each broken copy without proofs (`rattle build --unproved`) and runs it beside the proved program, to show its answer breaks the rule.

## 13. Python's base64 module is looser than the rule

Even with `validate=True`, Python's `base64.b64decode` accepts a last letter with non-zero fill bits (`Zh==` gives `f`). Python 3.12, the workshop's version, also accepts extra `=` after a complete text (`Zm9v=` gives `foo`). Python 3.13 refuses that one ("Excess padding not allowed"). `compare_base64.py` counts both kinds separately and fails on any other difference.

## 14. Don't edit a crate while Bazel builds it

A crate is one Rattle package, such as `base64-rattle`. A `bazel build` started in the background read the source while new functions were being added to it. It passed, and a later full build of the finished crate settled the question, but a result from that first build can't be trusted to describe either version. Wait for a build to finish before editing what it builds.

## Timings for the Base64 demo

Same machine. Every number below is measured.

- The proof: 14 trial runs (`bazel run //:base64.dev`) and 2 full builds, about 10 minutes by the clock from the first trial run to a passing `bazel build //:base64`. The first trial run in the new module took 38 seconds. A full build of the finished crate, with the library already checked, took 6 seconds.
- `check_proof_bites.sh`: 8 versions (7 broken and the control), each built with and without proofs, about 40 seconds in all.
- `compare_base64.py`: about 2 seconds for 6,256 inputs (256 fixed, the rest random), each run through the Rattle program once or twice.
- Compile and run speed: see `projects/speed/RESULTS.md`. `compile.py` took about 12 minutes, `run.py` about 3.
