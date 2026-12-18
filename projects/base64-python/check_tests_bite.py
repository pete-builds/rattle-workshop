"""Proves the tests can fail, by running them against deliberately broken versions of b64.

A passing test suite means nothing unless it would fail on a broken tool. Each broken
version below must make at least one test fail. If any broken version passes, the tests
have a blind spot, and this script exits with an error.
"""

import contextlib
import io
import sys
import unittest

import b64
import test_b64

real_encode = b64.encode
real_decode = b64.decode


def lenient_decode(text):
    """Accepts any fill bits: decodes as if they were zero, the way many decoders do."""
    if len(text) % 4 or len(text) < 4:
        return real_decode(text)
    for bits, cut in ((b"==", 15), (b"=", 3)):
        if text.endswith(bits) and len(text.rstrip(b"=")) == len(text) - len(bits):
            last = len(text) - len(bits) - 1
            letter = b64._VALUE.get(text[last])
            if letter is not None:
                text = text[:last] + bytes([b64.LETTERS[letter & ~cut]]) + text[last + 1:]
            break
    return real_decode(text)


def crashing_decode(text):
    """Raises an error on a bad byte, instead of returning None."""
    for c in text:
        if c not in b64.LETTERS and c != b64.PAD:
            raise ValueError("bad byte")
    return real_decode(text)


# Each entry: name -> (encode, decode). None keeps the real one.
BROKEN = {
    "does nothing: both directions return their input unchanged": (lambda data: data, lambda text: text),
    "forgets the padding": (lambda data: real_encode(data).rstrip(b"="), lambda text: real_decode(text + b"=" * (-len(text) % 4))),
    "uses the URL-safe letters - and _": (
        lambda data: real_encode(data).replace(b"+", b"-").replace(b"/", b"_"),
        lambda text: real_decode(text.replace(b"-", b"+").replace(b"_", b"/"))),
    "drops the last byte of a group of two": (lambda data: real_encode(data[:-1] if len(data) % 3 == 2 else data), None),
    "swaps the middle letters of each group": (
        lambda data: b"".join(t[:1] + t[2:3] + t[1:2] + t[3:] for t in (real_encode(data)[k:k + 4] for k in range(0, len(real_encode(data)), 4))),
        None),
    "accepts any fill bits": (None, lenient_decode),
    "accepts padding in the middle": (None, lambda text: b"".join(
        real_decode(text[k:k + 4]) or b"" for k in range(0, len(text), 4)) if len(text) % 4 == 0 and all(
        real_decode(text[k:k + 4]) is not None for k in range(0, len(text), 4)) else real_decode(text)),
    "skips bytes that are not letters": (None, lambda text: real_decode(bytes(c for c in text if c in b64.LETTERS or c == b64.PAD))),
    "accepts a missing \"=\"": (None, lambda text: real_decode(text + b"=" * (-len(text) % 4)) if len(text) % 4 != 1 else None),
    "crashes on a bad byte": (None, crashing_decode),
    "decodes 0 to 25 as a to z": (None, lambda text: real_decode(text.swapcase())),
}


def suite_passes():
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_b64)
    with contextlib.redirect_stderr(io.StringIO()):
        return unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite).wasSuccessful()


def main():
    if "--control" in sys.argv:
        # The correct tool, dressed up as a broken one. The checker must report it as missed,
        # which shows that a clean result is not an accident of a broken checker.
        BROKEN.clear()
        BROKEN["control: actually the correct tool"] = (real_encode, real_decode)
    if not suite_passes():
        print("The tests fail on the real tool. Fix that first.")
        return 1
    blind = []
    for name, (encode, decode) in BROKEN.items():
        b64.encode = encode or real_encode
        b64.decode = decode or real_decode
        try:
            caught = not suite_passes()
        finally:
            b64.encode, b64.decode = real_encode, real_decode
        print(f"{'caught ' if caught else 'MISSED '} {name}")
        if not caught:
            blind.append(name)
    if blind:
        print(f"\nThe tests missed {len(blind)} broken version(s).")
        return 1
    print(f"\nThe tests caught all {len(BROKEN)} broken versions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
