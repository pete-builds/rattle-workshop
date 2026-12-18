# Two small tools, each built twice

Each tool here is built two ways: once in Python, checked by **tests**, and once in Rattle, checked by a **proof**.

- **Blackout** blacks out passwords and keys in text: [blackout-python](blackout-python/) and [blackout-rattle](blackout-rattle/).
- **Base64** turns any bytes into text made of 64 safe letters, and back: [base64-python](base64-python/) and [base64-rattle](base64-rattle/).

The question behind both: **can a person who doesn't read code trust the result, by reviewing the rule while a machine checks the code?**

A few words used below:

- A **test** runs the code on examples and checks the answers. It covers the examples someone wrote, plus any it generates.
- A **proof** is a machine-checked argument that the code meets its contract for *every* possible input, not just examples. Rattle refuses to build code whose proof does not check.
- A **contract** is the promise a piece of code makes, written next to it. A **spec** (in Rattle, the file `specs/Lib.antt`) is where the rule the contract refers to is written out in a form a machine can check.
- A **broken version** is a copy of the code with a mistake put in on purpose, to show that the tests or the proof catch it.
- An AI agent (Claude Code, using the instruction packs Rattle ships for AI agents) wrote the code, the tests and the proofs for both demos.

## Side by side

| | Blackout | Base64 |
|---|---|---|
| The rule | Every byte of a secret becomes `#`, and every other byte stays exactly as it was | Standard Base64. Three promises: round trip, letters only (with the right length), and a decoder that never crashes and accepts only real encodings |
| Python: what is checked | 14 tests, plus 4,000 generated texts | 13 tests, plus 29,000 generated inputs |
| Python: do the tests catch mistakes? | 13 of 13 broken versions caught | 11 of 11 broken versions caught |
| Rattle: what is checked | Every possible text | Every possible input |
| Rattle: does the proof catch mistakes? | 5 of 5 broken versions refused | 7 of 7 broken versions refused, each shown running and giving a wrong answer |
| Do the halves agree? | Yes, on 3,000 random texts | Yes, on 6,256 inputs (256 fixed, the rest random), valid and invalid |
| What a person reviews to trust the Rattle half | The rule in `specs/Lib.antt`, written as byte numbers. [RULE.md](blackout-rattle/RULE.md) gives a number table | Three promises, short enough to read in English, and the alphabet, written as letters, so no number table is needed. That it is *standard* Base64 needs one more table, or trust in the cross-checks: [RULE.md](base64-rattle/RULE.md) |
| Proof work | About 15 minutes | About 10 minutes |

Every "caught", "refused" and "agree" above comes with a control: a run of the same check, set up so it must fail, which shows the check can fail.

## What the two demos show

1. **A proof removes the need to read the code.** You review the contract, plus the short unproved program around it and a check that no proof is switched off (RULE.md lists these), and trust Rattle to check the rest. With tests, you also have to trust that the tests ask enough.
2. **The rule can be readable, or not.** Blackout's rule is a scanner with modes and byte numbers: checking it against the English is real work. Base64's headline promises are each one line: "decoding what was encoded gives back the bytes", "every byte written is one of the 64 letters or `=`", "anything the decoder accepts is exactly what the encoder writes". A person can check those without a number table. The more a rule says *what* must be true instead of *how* to compute it, the easier it is to review. But a short promise can leave things open: these three would also hold for a Base64 with two letters swapped. Pinning it to the standard still takes the longer, exact rule, or the cross-checks against Python's and Go's libraries.
3. **A weak rule proves a useless tool.** Each Rattle half has a `weak/` folder. Blackout's: a tool that blacks out everything passes a rule that only says "same length, each byte kept or `#`". Base64's: an "encoder" that returns its input unchanged passes a rule whose only Base64 promise is "round trip". Both rules sound right and ask for too little. Tests fall into the same trap, which is why both Python halves check both directions.
4. **Neither check says whether the rule is the right rule.** Blackout misses bare keys like `sk-live123` and names like `DB_PASSWORD=x`. Base64 here refuses line breaks and the URL-safe letters. Those are choices a person has to make.
5. **Python's own Base64 is looser than the standard's strict reading.** It accepts `Zh==` as `f`, a second spelling of the same byte. The Rattle proof rules that out for this decoder. `compare_base64.py` shows where Python's module differs, and counts each kind.

## Speed

All measured on one desktop. Each number is the median (the middle value) of 5 runs. Details, fairness notes and every run's time: [speed/RESULTS.md](speed/RESULTS.md).

**From a one-line edit to a working binary:**

| | First build | After an edit |
|---|---|---|
| Rattle, with proofs (debug build) | 139 s (builds and checks Rattle's standard library once) | 2.2 s, or 3.3 s when the edit is in the proved code |
| Rattle, without proofs | 33 ms (its standard library already built) | about 1 ms (a running incremental session: it redoes only what the edit changed) |
| Go | 1.6 s (compiles the parts of Go's library it uses) | 0.19 s |

These are not like-for-like: the notes under each row say what each build includes.

Rattle's README aims for "less than 100ms from an edit to a binary in incremental mode". Without proofs, that holds here easily. With proofs, each edit costs a couple of seconds.

**Encoding and decoding 100 MiB (about 105 million bytes) of random bytes**, each tool run as a program that reads a file and writes one:

| | Encode | Decode |
|---|---|---|
| Rattle, proved, not tuned for speed | 0.41 s | 0.66 s |
| Go's own library | 0.29 s | 0.23 s |
| Python's own module (C) | 0.18 s | 0.22 s |
| The Python half (plain Python) | 6.1 s | 14.6 s |

The proved program was written for clarity, not speed, and its time includes a simple input loop. At 100 MiB, counting each program's reading, writing and start-up, it takes 1.4 to 2.9 times as long as Go's and Python's tuned libraries, and is 15 to 22 times faster than plain Python. At 10 MiB it encoded faster than the Go program (43 against 49 ms), where start-up and noise weigh more. The proof is about the answers, not the speed.

## What this is not

A learning demo. Not a security tool, and nothing here should be trusted with real secrets. Rattle is an unmaintained research preview.

## Run the comparisons

Inside the workshop (`./workshop.sh` from the repo root), from `/work`, which is this `projects/` folder:

```
(cd blackout-rattle && bazel build //cli:cli)
python3 compare_halves.py
python3 compare_halves.py --control     # must report disagreements

(cd base64-rattle && bazel build //cli:cli)
python3 compare_base64.py
python3 compare_base64.py --control         # must report disagreements
python3 compare_base64.py --control-stdlib  # must report other differences
```
