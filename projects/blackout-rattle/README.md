# Blackout, the Rattle version

The same tool as `../blackout-python`, written in Rattle. Instead of tests, Rattle proves that the code follows the rule for every possible text.

Read [RULE.md](RULE.md) first. It has the rule in plain English, the formal version beside it, and the one thing a person still has to check.

```
user=bob password=hunter2 host=db     becomes     user=bob password=####### host=db
```

## What is here

| Path | What it is |
|---|---|
| `src/lib.rt` | The code, and its one-line contract |
| `specs/Lib.antt` | The rule, written so a machine can check it. **This is what a person reviews.** |
| `proofs/` | The proof that the code meets the contract. Nobody needs to read it: Rattle checks it |
| `cli/` | A small program around the proved function, which reads and writes text |
| `weak/` | The weak-rule trap: a useless tool that a weak contract lets through |
| `check_proof_bites.sh` | Shows that Rattle refuses broken versions of the code |

## What was checked

- **The proof:** `bazel build //:blackout` succeeds, so Rattle accepts that the code gives exactly what the rule describes, for every text.
- **The proof catches mistakes:** `check_proof_bites.sh` builds five broken versions against the unchanged rule: one hides everything, one hides nothing, one forgets the label `token`, one ignores letter case, and one lets a secret run past a line break. Rattle refuses all five. A harmless change still passes.
- **The weak-rule trap is real:** `bazel build //weak:weak` succeeds for a tool that hides everything, because its contract never says which bytes to keep.
- **Both halves agree:** `../compare_halves.py` runs this version and the Python version on 3,000 random texts. Their outputs are identical, byte for byte. With one label removed from the Python version, the same script finds 39 disagreements, so a clean result is not an accident.

## Proof effort

Most of the proof was found by Rattle's default tactic. The hand-written parts are two loop invariants, one fact about lists, and two short answers about comparing bytes. The weak-rule trap needed one more loop invariant and one short answer.

## Run it

Inside the workshop, from `/work/blackout-rattle`:

```
bazel build //:blackout                     # the proof
bazel build //cli:cli                       # the program
echo "password=hunter2" | bazel-bin/cli/cli
./check_proof_bites.sh                      # about 10 minutes
bazel build //weak:weak                     # the weak-rule trap
```

The first build on a new machine also checks Rattle's standard library, which takes a few minutes.
