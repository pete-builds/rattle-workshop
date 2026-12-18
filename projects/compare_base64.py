"""Runs three Base64 tools on the same random inputs and compares them:

- the Python half (base64-python/b64.py), checked by tests,
- the Rattle half (base64-rattle's cli), proved,
- Python's own base64 module, in its strict mode (validate=True).

The two halves follow one rule, so they must agree on every input, valid or not. Python's
own module follows the same standard but is knowingly looser in two places, and those
cases are counted and shown, not hidden:

- it accepts a last letter whose fill bits are not zero ("Zh==" gives "f"), and
- on Python 3.12 (the workshop's), it accepts extra "=" after a text that is already
  complete ("Zm9v=" gives "foo"). Python 3.13 refuses that.

Any other difference is a failure.

Run inside the workshop, from /work, after building the Rattle program:
    (cd base64-rattle && bazel build //cli:cli)
    python3 compare_base64.py            # the real comparison
    python3 compare_base64.py --control  # a deliberately wrong Python half: must disagree
    python3 compare_base64.py --control-stdlib  # Python's module in its loose mode: must
                                                # show differences beyond the two known ones
"""

import base64
import binascii
import random
import subprocess
import sys

sys.path.insert(0, "base64-python")
import b64  # noqa: E402

RATTLE = "base64-rattle/bazel-bin/cli/cli"
LETTERS = b64.LETTERS


def rattle(mode, data):
    run = subprocess.run([RATTLE, mode], input=data, capture_output=True)
    if run.returncode == 0:
        return run.stdout
    if mode == "decode" and run.returncode == 1 and run.stderr == b"invalid\n":
        return None
    raise RuntimeError(f"rattle cli {mode} failed: {run.returncode} {run.stderr!r}")


def stdlib_decode(text):
    try:
        return base64.b64decode(text, validate="--control-stdlib" not in sys.argv)
    except (binascii.Error, ValueError):
        return None


def zero_fill_bits(text):
    """The same text with the last letter's fill bits set to zero, as an encoder would write it."""
    body = text.rstrip(b"=")
    cut = {2: 15, 1: 3}.get(len(text) - len(body))
    if cut is None or not body or body[-1] not in LETTERS:
        return text
    return body[:-1] + bytes([LETTERS[LETTERS.index(body[-1]) & ~cut]]) + text[len(body):]


def texts(rng, count):
    """Random texts: about half are real encodings with a few bytes changed, half are random."""
    junk = b"=\n -_*\x00\xff\xc3"
    for _ in range(count):
        if rng.random() < 0.5:
            text = bytearray(b64.encode(bytes(rng.randrange(256) for _ in range(rng.randint(0, 12)))))
            for _ in range(rng.randint(0, 2)):
                choice = rng.random()
                pos = rng.randint(0, len(text))
                new = rng.choice(LETTERS + junk)
                if choice < 0.5 and pos < len(text):
                    text[pos] = new
                elif choice < 0.75:
                    text.insert(pos, new)
                elif text:
                    del text[min(pos, len(text) - 1)]
            yield bytes(text)
        else:
            yield bytes(rng.choice(LETTERS + junk) for _ in range(rng.randint(0, 16)))


def main():
    python_decode = b64.decode
    if "--control" in sys.argv:
        # A deliberately wrong Python half: it accepts any fill bits, like Python's own module.
        def python_decode(text):
            return b64.decode(zero_fill_bits(text))
    rng = random.Random(20261218)
    halves_differ = stdlib_fill = stdlib_extra = stdlib_other = 0

    def halves(kind, item, py, ra):
        nonlocal halves_differ
        if py != ra:
            halves_differ += 1
            if halves_differ <= 3:
                print(f"halves differ ({kind}) on {item!r}:\n  python {py!r}\n  rattle {ra!r}")

    inputs = [bytes([b]) for b in range(256)] + [bytes(rng.randrange(256) for _ in range(rng.randint(0, 100)))
                                                  for _ in range(2000)]
    for data in inputs:
        text = b64.encode(data)
        halves("encode", data, text, rattle("encode", data))
        if text != base64.b64encode(data):
            stdlib_other += 1
            print(f"stdlib encodes differently: {data!r}")
        halves("decode", text, python_decode(text), rattle("decode", text))
        if stdlib_decode(text) != data:
            stdlib_other += 1
            print(f"stdlib does not decode {text!r} back")

    accepted = 0
    for text in texts(rng, 4000):
        ours = python_decode(text)
        accepted += ours is not None
        halves("decode", text, ours, rattle("decode", text))
        theirs = stdlib_decode(text)
        if theirs == ours:
            continue
        if ours is None and theirs is not None and zero_fill_bits(text) != text and b64.decode(zero_fill_bits(text)) == theirs:
            stdlib_fill += 1
            continue
        if ours is None and theirs is not None and text.endswith(b"=") and b64.decode(text.rstrip(b"=")) == theirs:
            stdlib_extra += 1
            continue
        stdlib_other += 1
        if stdlib_other <= 3:
            print(f"stdlib differs on {text!r}: ours {ours!r}, stdlib {theirs!r}")

    # The known difference, shown on purpose.
    for text in (b"Zh==", b"Zm9=", b"Zm9v="):
        print(f"{text.decode()}: the Python half says {python_decode(text)!r}, the Rattle half says "
              f"{rattle('decode', text)!r}, Python's base64 says {stdlib_decode(text)!r}")

    print(f"{len(inputs)} byte strings encoded and decoded back by all three tools")
    print(f"{4000} random texts decoded ({accepted} valid, {4000 - accepted} invalid)")
    print(f"the two halves disagree: {halves_differ}")
    print(f"Python's base64 accepts non-zero fill bits (known difference): {stdlib_fill}")
    print(f"Python's base64 accepts extra '=' after a complete text (known, Python {sys.version_info[0]}.{sys.version_info[1]}): {stdlib_extra}")
    print(f"Python's base64 differs for any other reason: {stdlib_other}")
    return 1 if halves_differ or stdlib_other else 0


if __name__ == "__main__":
    sys.exit(main())
