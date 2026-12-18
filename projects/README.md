# One tool, built twice

A small tool that blacks out passwords and keys in text, built two ways:

- **[blackout-python](blackout-python/)**, checked by tests.
- **[blackout-rattle](blackout-rattle/)**, checked by a proof.

Both follow the same one-line rule:

> Every byte of a secret becomes `#`, and every other byte stays exactly as it was.

```
user=bob password=hunter2 host=db     becomes     user=bob password=####### host=db
```

The question behind the demo: **can a person who doesn't read code trust the result, by reviewing the rule while a machine checks the code?**

Two words used below: a **contract** is the promise a piece of code makes, written next to it. A **spec** (in Rattle, the file `specs/Lib.antt`) is where the rule the contract refers to is written out in a form a machine can check.

## Side by side

| | Python, with tests | Rattle, with a proof |
|---|---|---|
| What is checked | 14 tests, plus 4,000 generated texts | Every possible text |
| Do the checks catch mistakes? | Yes: 13 of 13 broken versions caught | Yes: 5 of 5 broken versions refused |
| What a person must review to trust it | The rule, **and** whether the tests cover it | The rule in `specs/Lib.antt`, and the one-line contract that names it |
| How readable that is | Tests are code | The rule is formal, with byte numbers. [RULE.md](blackout-rattle/RULE.md) puts it beside plain English |
| Cost to build | Minutes | About 15 minutes of proof work, done by an AI agent (Claude Code, using the instruction packs Rattle ships for AI agents), plus a 3-hour one-time compiler build |

**Do the two halves agree?** Yes. `compare_halves.py` runs both on 3,000 random texts, and every output is identical, byte for byte. With one label removed from the Python version, the same script finds 39 disagreements, which shows the comparison can fail.

## What this shows

1. **A proof removes the need to read the code.** You review the rule, plus the one-line contract that points the code at it, and you trust Rattle to check the rest. With tests, you also have to trust that the tests ask enough.
2. **A proof does not remove the need to review the rule.** The rule here is written as byte numbers and modes. Checking that it says what the English says is real work. RULE.md walks through it row by row.
3. **A weak rule proves a useless tool.** The `weak/` folder has a tool that blacks out everything, and Rattle proves it meets a rule that only says "same length, each byte kept or `#`". The rule sounds right and asks for too little. The same mistake is easy to make in tests: a test that only checks secrets are hidden passes for a tool that hides everything. Both halves here check both directions for that reason.
4. **Neither check says whether the rule is the right rule.** It misses bare keys like `sk-live123`, names like `DB_PASSWORD=x`, `password = x` with spaces around the `=`, JSON, values with spaces inside, and labels not on the list. Those are choices a person has to make.

## What this is not

A learning demo. Not a security tool, and nothing here should be trusted with real secrets. Rattle is an unmaintained research preview.

## Run the comparison

Inside the workshop (`./workshop.sh` from the repo root), from `/work`, which is this `projects/` folder:

```
(cd blackout-rattle && bazel build //cli:cli)
python3 compare_halves.py
python3 compare_halves.py --control     # must report disagreements
```
