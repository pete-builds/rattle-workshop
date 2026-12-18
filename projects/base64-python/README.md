# Base64, the Python version

Base64 turns any bytes into text made of 64 safe letters, so the bytes can travel through email, configuration files or anything else that only expects plain text. (A **byte** is a number from 0 to 255, made of 8 **bits**, each a 0 or a 1.) This half is checked by tests.

## The rule

Standard Base64, as in RFC 4648 (the standard that defines Base64), with `=` padding and no line breaks.

- **Encoding.** Every 3 bytes become 4 letters. The 64 letters are `A` to `Z`, `a` to `z`, `0` to `9`, `+` and `/`. A last group of 1 or 2 bytes is filled out with zero bits and ends in `==` or `=`.
- **Decoding** accepts exactly what encoding can write, and nothing else. Anything else is **invalid**: a length that is not a multiple of 4, a byte that is not one of the 64 letters, padding anywhere but the end, or a last letter whose fill bits are not zero (see below).

```
foobar     becomes     Zm9vYmFy
f          becomes     Zg==
```

Three promises follow from the rule:

1. **Round trip.** Decoding what was encoded gives back exactly the original bytes.
2. **Letters only.** The encoder writes only the 64 letters plus `=` padding, and its output is 4 characters (letters or `=`) for every 3 bytes, rounded up.
3. **Never crashes.** The decoder never crashes, on any input, and says "invalid" for anything that is not exactly what the encoder would write.

This is the same rule the Rattle version proves. The code here does not use Python's own `base64` module, so comparing them checks two separate programs. (The same AI agent wrote both.) `../compare_base64.py` checks all three against each other.

**Fill bits.** Each letter carries 6 bits. One byte is 8 bits, but two letters carry 12, so 4 bits are left over. Those must be zero. `Zg==` stands for the byte `f`. `Zh==` differs only in those extra bits, so no encoder writes it, and this decoder calls it invalid. Many decoders, Python's own among them, accept it and quietly return `f`. That means one value has two spellings, which matters when texts are compared or signed.

## What the tests check

- **Both directions.** Round trip alone is not enough: a "tool" that returns its input unchanged passes every round-trip test. So the tests also check what the encoder writes, letter by letter, against the examples in RFC 4648 and against every one of the 64 letters.
- **Edges.** 0, 1, 2 and 3 bytes; every byte value from 0 to 255, alone and all together.
- **Refusals.** Wrong lengths, padding in the wrong place, bytes that are not letters (including a line break, a space, the URL-safe `-` and `_`, and non-ASCII), and non-zero fill bits.
- **The three promises on generated inputs.** 2,000 random byte strings for the round trip, 2,000 for letters and length, 20,000 random letter strings to check that whatever the decoder accepts is exactly what the encoder writes, and 5,000 random byte strings that must never crash the decoder.

## Do the tests actually catch mistakes?

`check_tests_bite.py` runs the tests against 11 deliberately broken versions: one that does nothing in both directions (it passes every round-trip test), one that forgets the padding, one that uses the URL-safe letters, one that drops a byte, one that swaps two letters, one decoder that accepts any fill bits, one that accepts padding in the middle, one that skips bad bytes, one that accepts a missing `=`, one that crashes on a bad byte, and one that mixes up upper and lower case. The tests catch all 11. `python3 check_tests_bite.py --control` feeds the checker the correct tool dressed up as a broken one, and it must report a miss, so a clean result is not an accident of a broken checker.

## What tests can't tell you

Tests check the examples someone thought of, plus some thousands of random ones. They cannot show the promises hold for *every* possible input. That is what the Rattle version is for.

## Run it

Inside the workshop (`./workshop.sh`), from `/work/base64-python`:

```
python3 -m unittest -v
python3 check_tests_bite.py
python3 check_tests_bite.py --control      # must report a miss
printf 'foobar' | python3 b64.py encode
printf 'Zm9vYmFy' | python3 b64.py decode
```

The decoder takes the text exactly: `echo` adds a line break, which is not a letter, so use `printf`.
