# Speed: measured, not guessed

Every number on this page is **measured** on one machine, as the median of 5 runs, by the scripts in this folder. The raw times of every run are in `compile.json` and `run.json`, and `report.py` prints the tables below from them.

## The machine and the versions

- 13th Gen Intel Core i7-13700F (24 threads), 15.5 GiB of memory, Linux 6.18.67.
- Everything ran inside the workshop container (rootless Podman 5.8.11, the workshop image on Ubuntu 24.04), capped at 12 GB of memory, one measurement container at a time. It is a desktop, not a quiet benchmark machine, so expect some noise.
- Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, with Bazel 9.3.1.
- Go 1.27.5, installed in the container's toolchain volume by `setup-go.sh` (SHA-256 checked, pinned from go.dev).
- Python 3.12.3 (the container's).

## The exact commands

Inside the workshop (`./workshop.sh` from the repo root), from `/work`, which is the `projects/` folder:

```
bash speed/setup-go.sh
(cd base64-rattle && bazel build //cli:cli)
cd speed
python3 compile.py      # about 12 minutes
python3 run.py          # about 3 minutes
python3 report.py       # prints the tables below
```

## Compile speed: from a one-line edit to a working binary

Rattle's README says it "aims for 10x faster debug builds than Rust" and "less than 100ms from an edit to a binary in incremental mode". It says nothing about Go. Rust was not measured here, so this page can't check the "10x" part.

What each column means:

- **First build:** from nothing. For Rattle with proofs, after `bazel clean`, so it includes compiling Rattle's standard library and checking its proofs. For Go, with an empty build cache, so it includes compiling the parts of Go's standard library the program uses. For Rattle without proofs, the standard library is already built (by Bazel, untimed), as Rattle's README describes.
- **Edit to the program:** change the usage line of the program's main file to a text no build has seen, then build. The new binary must print the new line, or the run does not count.
- **Edit to the proved library:** add a one-line function to `src/lib.rt`, then build. The binary must still encode `foobar` correctly. With proofs, this re-checks the library's proofs.

Rattle with proofs builds a debug binary here (quick to make, not optimized; the copy drops `o3 = True`, Rattle's switch for an optimized build), since the README's aim is about debug builds. Rattle without proofs uses `rattle build --unproved` for the first build, and a running `rattle build --unproved --incremental` session for edits. That session stays open and redoes only what an edit changed. It rebuilds when it reads a line on its input (it does not watch files; `--watch` is the mode that does), and the time is from sending that line to its `ok`. Before each request, `compile.py` checks that the binary has not changed since the edit, so no rebuild happened early, and after it, that the new binary works. Go uses `go build`, which always optimizes.

| Measured, median of 5 | First build | Edit to the program, then build | Edit to the proved library, then build |
|---|---|---|---|
| Rattle with proofs (bazel build) | 139.39 s | 2.13 s | 3.40 s |
| Rattle without proofs (rattle build --unproved) | 33.1 ms | 3.7 ms | 2.6 ms |
| Go (go build) | 1.70 s | 197.9 ms | (not applicable) |

What this says, and what it doesn't:

- **Rattle's incremental claim holds here.** Without proofs, an edit becomes a working binary in a few milliseconds, far under the README's 100 ms. An earlier run of `compile.py`, before the check for early rebuilds was added, measured 1.1 ms and 0.7 ms. The check waits half a second before each request, which may let the machine slow down while idle; that cause is a guess, not measured. The numbers above are from the run with the check.
- **Proofs cost seconds per edit, not milliseconds.** With proofs, an edit to the program takes about 2.1 seconds, and an edit to the proved code about 3.4 seconds. The first build takes over 2 minutes. Most of that is building and checking Rattle's standard library, by inference rather than a separate measurement: once the library is built, a whole build of this demo's own code takes a few seconds. It happens once per folder, not per edit.
- **Go is not a like-for-like comparison.** `go build` starts a fresh process each time and always optimizes. Rattle's incremental session stays running and patches the binary. Rattle's unproved first build also starts with its standard library already built, while Go's first build compiles the parts of its library it needs. So "Rattle without proofs rebuilds faster than Go" is true of these measurements, but it compares a resident incremental compiler with a one-shot one.

## Run speed: encoding and decoding big files

Each tool is run as a program that reads a file on its standard input (the stream a program reads from) and writes its standard output (the stream it writes to) to a file. Before timing each size, `run.py` checked that all four tools give identical output, byte for byte, both ways, at both sizes. The input is random bytes from a fixed seed.


**10 MiB of random bytes** (measured, median of 5; speed is MiB of original data per second)

| Tool | Encode | Decode |
|---|---|---|
| Rattle cli (O3) | 43.3 ms (231 MiB/s) | 70.3 ms (142 MiB/s) |
| Go, encoding/base64 | 49.1 ms (203 MiB/s) | 39.6 ms (252 MiB/s) |
| Python half (plain Python) | 619.7 ms (16 MiB/s) | 1.50 s (7 MiB/s) |
| Python's base64 module (C) | 31.9 ms (313 MiB/s) | 35.4 ms (282 MiB/s) |

**100 MiB of random bytes** (measured, median of 5; speed is MiB of original data per second)

| Tool | Encode | Decode |
|---|---|---|
| Rattle cli (O3) | 411.5 ms (243 MiB/s) | 656.8 ms (152 MiB/s) |
| Go, encoding/base64 | 290.6 ms (344 MiB/s) | 225.9 ms (443 MiB/s) |
| Python half (plain Python) | 6.07 s (16 MiB/s) | 14.64 s (7 MiB/s) |
| Python's base64 module (C) | 180.2 ms (555 MiB/s) | 223.8 ms (447 MiB/s) |

What each comparison is, and isn't, fair for:

- **Rattle cli:** the proved `encode` and `decode` functions, built with `o3 = True`, inside a small unproved program that reads standard input one 64 KiB block at a time and copies it into a growing list one byte at a time, then writes the result. That I/O loop is part of every Rattle time, and was not measured on its own. The proved code itself is written for clarity: each letter is worked out with comparisons, not looked up in a table, and nothing was tuned for speed.
- **Go:** Go's own `encoding/base64`, a tuned library, called from a short program (`go/main.go`). Its decoder is set to strict mode, so it refuses non-zero fill bits like the rule. It also skips line breaks, which the rule doesn't, but the test files have none.
- **Python half:** this demo's plain Python, about 16 MiB/s encoding and 7 MiB/s decoding. It is here to show the cost of plain Python, not as a contender.
- **Python's base64 module:** Python calling C code. It is the fastest encoder here, and ties Go at decoding 100 MiB. Each run also includes starting Python, which matters more at 10 MiB than at 100 MiB. That start-up time was not measured on its own.
- **10 MiB times are short**, so starting each program and the machine's noise matter more there: Go's 10 MiB encode times ranged from 28 to 67 ms across its five runs. Prefer the 100 MiB numbers.

In short, as measured at 100 MiB: the proved Rattle program, untuned, encodes at about 240 MiB/s and decodes at about 150 MiB/s. It takes 1.4 to 2.9 times as long as tuned Go and C, and is 15 to 22 times faster than plain Python. Nothing here is a proof about speed: the proof is about the answers.
