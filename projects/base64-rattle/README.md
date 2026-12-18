# Base64, the Rattle version

The same tool as `../base64-python`, written in Rattle. Instead of tests, Rattle proves that the code keeps its promises for every possible input.

Read [RULE.md](RULE.md) first. It has the three promises in plain English beside the contracts that state them, and the checks a person still has to make.

```
foobar     becomes     Zm9vYmFy
Zh==       is          invalid
```

## What is here

| Path | What it is |
|---|---|
| `src/lib.rt` | The code, `encode` and `decode`, with their contracts |
| `specs/Lib.antt` | The rule, standard Base64, written so a machine can check it |
| `proofs/` | The proof that the code meets the contracts. Nobody needs to read it: Rattle checks it |
| `cli/` | A small program around the two functions: `cli encode` or `cli decode`, reading its input stream (standard input) and writing its output stream (standard output) |
| `weak/` | The weak-rule trap: a do-nothing "encoder" that a contract whose only Base64 promise is the round trip lets through |
| `check_proof_bites.sh` | Shows that Rattle refuses broken versions of the code |

## What was checked

- **The proof:** `bazel build //:base64` succeeds and prints no axioms (facts assumed without proof; RULE.md explains), so Rattle accepts every contract: the exact rule, round trip, letters only, length, and "only real encodings" for every input, and that `decode` never crashes.
- **The proof catches mistakes:** `check_proof_bites.sh` builds seven broken versions against the unchanged contracts, runs each one without proofs to show what it does wrong, and checks that Rattle refuses it. Rattle refuses all seven. A harmless rewording still passes.
- **The weak-rule trap is real:** `bazel build //weak:weak` succeeds for an "encoder" that returns its input unchanged, because its only promise about Base64 is the round trip.
- **The halves agree:** `../compare_base64.py` runs this program, the Python half and Python's own `base64` module on the same random inputs. The two halves agree on all of them. See `../README.md`.

## Proof effort

An AI agent (Claude Code, using the instruction packs Rattle ships for AI agents) wrote the code and the proofs: 14 trial runs and 2 full builds, about 10 minutes by the clock from the first trial run to the passing build. Rattle's default tactic (its automatic proof search) found most of the proof, including every check that no number overflows and no index goes out of bounds. The hand-written parts are two loop invariants (a fact that stays true on every pass of a loop), one answer for each way `decode` can return, and a few facts about the rule itself, proved step by step over the length of the text: that the rule's `decode` undoes its `encode`, and the other way round.

## Run it

Inside the workshop, from `/work/base64-rattle`:

```
bazel build //:base64                       # the proof
bazel build //cli:cli                       # the program
printf 'foobar' | bazel-bin/cli/cli encode
printf 'Zm9vYmFy' | bazel-bin/cli/cli decode
./check_proof_bites.sh                      # under a minute
bazel build //weak:weak                     # the weak-rule trap
```

The first build on a new machine also checks Rattle's standard library, which takes a few minutes. The decoder takes the text exactly: `echo` adds a line break, which is not a letter, so use `printf`.
