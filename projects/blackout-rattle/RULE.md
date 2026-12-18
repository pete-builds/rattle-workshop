# The rule, and what a person has to check

## The rule in one line

> Every byte of a secret becomes `#`, and every other byte stays exactly as it was.

A **secret** is the value after a label, and nothing else. A label is `password`, `passwd`, `pwd`, `secret`, `token`, `api_key` or `apikey`, in any letter case, directly followed by `=` or `:`, and not glued to a letter, digit or `_` in front. The value starts after any spaces or tabs, and runs to the next space, tab, line break or the end of the text.

## What the machine checks

The tool's contract is one line, in `src/lib.rt`:

```
ensures { result ≡ specs.blackout text.now }
```

It says: whatever text goes in, what comes out is exactly what `specs.blackout` describes. Rattle proves this for **every possible text**, not just examples. `bazel build //:blackout` succeeds only if the proof checks.

## What a person has to check

The proof connects the code to `specs/Lib.antt`. Nothing connects `specs/Lib.antt` to the English rule above. **That step is the human's job.** Beyond the one contract line above, you do not need to read the code in `src/` or the proofs in `proofs/`. Three short checks remain: that `BUILD.bazel` has no `proved = False` and no `axioms` (either would switch proofs off or assume facts without proof), that the build prints no axioms, and that you remember the program in `cli/` around the function is not itself proved. You also have to trust Rattle to check the proofs, as the last section says.

Here is the English rule beside its formal version, piece by piece:

| The English rule says | `specs/Lib.antt` says | What to check |
|---|---|---|
| A label is `password`, `passwd`, `pwd`, `secret`, `token`, `api_key` or `apikey` | `is_label`, written as byte numbers | That the numbers spell those words. 112 is `p`, 97 is `a`, 115 is `s`, 119 is `w`, 111 is `o`, 114 is `r`, 100 is `d`, 101 is `e`, 99 is `c`, 116 is `t`, 107 is `k`, 110 is `n`, 105 is `i`, 121 is `y`, 95 is `_` |
| In any letter case | `lower`: bytes 65 to 90 (A to Z) become 97 to 122 (a to z) | That only capital letters change |
| Followed by `=` or `:` | `is_sep`: 61 or 58 | 61 is `=`, 58 is `:` |
| Not glued to a letter, digit or `_` in front | `is_word`, and `next_word`, which starts a new word after any other byte | That the current word is only letters, digits and `_` |
| Spaces and tabs after the `=` or `:` are skipped | Mode 1 in `next_mode` and `out_byte`: a blank keeps mode 1 and is kept | 32 is space, 9 is tab |
| The value runs to a space, tab, line break or the end | `is_end`: 32, 9, 10 or 13. Mode 2 ends at one | 10 is line feed, 13 is carriage return |
| Every byte of the value becomes `#` | `out_byte` gives 35 in modes 1 and 2 for any byte that is not an end | 35 is `#` |
| Every other byte stays exactly as it was | `out_byte` gives the byte back in mode 0, and for blanks and ends | That no other case changes a byte |

If any row does not match, the proof is still true, but it proves the wrong rule.

## The weak-rule trap

A rule can be proved and still be useless. The folder `weak/` shows this on purpose.

Its tool blacks out **every** byte, secret or not. Its contract promises only:

1. the output is as long as the input, and
2. each output byte is either the input's byte or `#`.

That sounds like the rule. Rattle proves it: `bazel build //weak:weak` succeeds. But the contract never says **which** bytes must be kept, so a tool that hides everything passes. So would a tool that hides nothing.

The real contract above has no such gap: `check_proof_bites.sh` builds five broken versions of the tool, including "hides everything" and "hides nothing", and Rattle refuses all five. It also accepts one harmless change, which shows the check can tell the difference.

This is the point a person reviewing a rule has to keep in mind: **a proof says the code matches the rule, never that the rule asks for enough.**

## What the rule does not cover

These are choices, not bugs. A reviewer should decide if they are acceptable.

- Bare keys with no label, such as `sk-live123`, are left alone.
- Names that contain a label, such as `DB_PASSWORD=x` or `GITHUB_TOKEN=y`, are left alone: the label is glued to a word.
- A space before the `=`, as in `password = hunter2`, means no label is found.
- JSON, such as `{"password": "hunter2"}`, is left alone: a quote sits between the label and the `:`.
- A label glued to a word, such as `mypassword=x`, is left alone.
- A value with a space inside it, such as `password="two words"`, is hidden only up to the space.
- Labels not on the list, such as `pass=` or `auth=`, are left alone.

## What the proof does not cover

- The small program in `cli/` that reads and writes text is proved safe, not correct. Only the `blackout` function carries the proof.
- Rattle's proofs rest on its model of the x86 processor and Linux, and on Rattle itself being right. Rattle is an unmaintained research preview.
- This is a learning workshop, not a security tool.
