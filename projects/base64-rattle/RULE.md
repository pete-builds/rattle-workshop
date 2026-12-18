# The rule, and what a person has to check

## The three promises

These are the contracts in `src/lib.rt`, each next to what it says. Rattle proves every one for **every possible input**, not just examples.

| Promise | The contract | What it says |
|---|---|---|
| 1. Round trip | `encode`: `ensures round_trip { specs.decode result ≡ Some data.now }` | Decoding what `encode` wrote gives back exactly the bytes it was given. (The clause uses the rule's decoder, `specs.decode`. The real `decode` is proved equal to it, by its `exact` clause below.) |
| 2. Letters only | `encode`: `ensures letters_only { specs.letters_and_padding result }` | Every byte `encode` writes is one of the 64 letters or `=`. |
| 2. Length | `encode`: `ensures length { length result ≡ 4 * ((length data.now + 2) / 3) }` | 4 characters (letters or `=`) for every 3 bytes, rounded up. `(n + 2) / 3` is n divided by 3, rounded up, in whole numbers. |
| 3. Never crashes | `decode` is marked `#[total]` | On any input, `decode` returns, without crashing and without running forever. |
| 3. Only real encodings | `decode`: `ensures canonical { (decoded : List ℕ) → result ≡ Some decoded → specs.encode decoded ≡ text.now }` | If `decode` accepts a text, that text is exactly what the rule's encoder writes for the bytes it returned (and the real `encode` is proved equal to the rule's). Anything else gets `None`, which means "invalid". |

To read the clauses: `≡` means "equals", `→` means "implies", `Some x` is an answer and `None` is "invalid", `result` is what the function returns, and `data.now` or `text.now` is its input. `(decoded : List ℕ) → ...` means "for every list of numbers `decoded`, ...".

Promises 1 and 3, together with the two `exact` clauses below, say that `decode` accepts **exactly** the texts `encode` can write, and gives back what was encoded. So there is one spelling of every value, and no other text gets through.

Promise 2's letters are defined in one place, `specs/Lib.antt`:

```
letter v =
  cond (ltb v 26) (b'A' + v)
    (cond (ltb v 52) (b'a' + (v - 26))
      (cond (ltb v 62) (b'0' + (v - 52))
        (cond (eqb v 62) b'+' b'/')))

is_letter c = (v : ℕ) × (v < 64) × (letter v ≡ c)
```

Read it as: numbers 0 to 25 are `A` to `Z`, 26 to 51 are `a` to `z`, 52 to 61 are `0` to `9`, 62 is `+`, and 63 is `/`. (`cond test yes no` is "if test then yes else no", `ltb v 26` is "v < 26", and `b'A'` is the byte of the letter A.) A byte is one of the 64 letters if it is the letter of some number below 64. No number table is needed: the letters are written as letters.

## The exact rule behind the promises

The promises are derived from a more exact contract on each function:

```
encode:  ensures exact { result ≡ specs.encode data.now }
decode:  ensures exact { result ≡ specs.decode text.now }
```

`specs.encode` and `specs.decode` in `specs/Lib.antt` are standard Base64 (RFC 4648), written out:

| The English rule says | `specs/Lib.antt` says |
|---|---|
| Every 3 bytes become 4 letters of 6 bits each | `encode (a ∷ b ∷ c ∷ rest)`: the letters of `a / 4`, `a % 4 * 16 + b / 16`, `b % 16 * 4 + c / 64` and `c % 64`, then the rest. (`/` divides and drops the remainder, `%` is the remainder: so `a / 4` is the top 6 bits of `a`.) |
| A last group of 1 byte ends in `==`, of 2 bytes in `=` | The clauses for `a ∷ []` and `a ∷ b ∷ []` |
| Decoding takes whole groups of 4 | `decode` of 1 to 3 bytes is `None` |
| `=` may only end the last group | `decode` treats a group as padded only if nothing follows it (`is_empty rest`) |
| The fill bits must be zero | `last_one` refuses unless `b % 16` is 0, `last_two` unless `c % 4` is 0 |
| Any other byte is invalid | `value` gives `None` for anything not among the 64 letters |

**The promises alone do not make it standard Base64.** Any reversible code with one spelling per value, 64 letters and 4 letters per 3 bytes would also keep them, for example one with two letters swapped. That this is *standard* Base64 rests on this table, and on the cross-checks: `../compare_base64.py` and `../speed/run.py` find this program's output identical, byte for byte, to Python's and Go's own Base64 libraries on every valid input tried. So to trust the three promises, read the promises. To trust that it is standard Base64, also read this table, or trust those cross-checks.

## What a person has to check

The proof connects the code to the contracts. Nothing connects the contracts to what you *want*. **That step is the human's job.** You do not need to read the code in `src/` beyond the contracts above, or the proofs in `proofs/`. These checks remain:

1. The promises above say what you want. Read them in English.
2. `BUILD.bazel` has no `proved = False` and no `axioms`. Either would switch proofs off or assume facts without proof.
3. `bazel build //:base64` prints no axioms.
4. The program in `cli/` around the two functions is proved safe, not correct. It reads the input, calls the proved function, and writes the result.
5. You trust Rattle to check the proofs (see the last section).

## The weak-rule trap

A promise can be proved and still not be enough. The folder `weak/` shows this on purpose.

Its "encoder" returns its input unchanged, and its "decoder" does the same. That is useless: the output is not Base64. But its only promise about Base64 is the round trip (its other two clauses just say that `encode` and `decode` copy):

```
round_trip: ensures round_trip { result ≡ Some data.now }
```

Rattle proves it: `bazel build //weak:weak` succeeds. Round trip alone is easy to meet by doing nothing. That is why the real contract also has promise 2, which says what the text must look like, and the exact rule. `check_proof_bites.sh` builds the do-nothing encoder against the real contract, and Rattle refuses it.

The same trap exists for tests: a round-trip test passes for a tool that does nothing. The Python half's `check_tests_bite.py` shows its tests catch that.

**A proof says the code matches the contract, never that the contract asks for enough.**

## Does the proof catch mistakes?

`check_proof_bites.sh` builds seven broken versions of `src/lib.rt` against the unchanged contracts. Each one compiles and runs without proofs, and the script shows it misbehaving: an encoder that copies its input, one that writes `-` for `+`, one that forgets the padding, one that swaps two letters; a decoder that accepts non-zero fill bits, one that accepts padding in the middle, and one that accepts `-` as `+`. Rattle refuses all seven. One harmless rewording still passes.

## What is not covered

- **Line breaks.** This is Base64 with no line breaks. Text broken into lines of 76 letters, as in email (MIME), is "invalid" here.
- **Other alphabets.** The URL-safe alphabet (`-` and `_`) and Base64 without padding are not accepted.
- **The program around the functions.** `cli/` is proved safe, not correct.
- **Speed.** Nothing is proved about speed. See `../speed/RESULTS.md` for measurements.
- **Rattle itself.** The proofs rest on Rattle's model of the x86 processor and Linux, and on Rattle being right. Rattle is an unmaintained research preview.
- This is a learning workshop, not a security tool.
