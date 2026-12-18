"""Proves the tests can fail, by running them against deliberately broken versions of blackout.

A passing test suite means nothing unless it would fail on a broken tool. Each broken
version below must make at least one test fail. If any broken version passes, the tests
have a blind spot, and this script exits with an error.
"""

import contextlib
import io
import sys
import unittest

import blackout
import test_blackout

real = blackout.blackout


def drop_label(label):
    """A pattern gap: the tool runs, but one label is missing from its list."""
    def broken(text):
        saved = blackout.LABELS
        blackout.LABELS = tuple(x for x in saved if x != label)
        try:
            return real(text)
        finally:
            blackout.LABELS = saved
    return broken


BROKEN = {
    "hides nothing (the tool is never wired in)": lambda text: text,
    "hides everything": lambda text: bytes([blackout.MASK]) * len(text),
    "returns nothing": lambda text: b"",
    "drops the secret instead of masking it": lambda text: real(text).replace(bytes([blackout.MASK]), b""),
    "ignores letter case": lambda text: real(text) if text == text.lower() else text,
    "lets a secret run past a line break": lambda text: real(text.replace(b"\n", b"\x00")).replace(b"\x00", b"\n"),
    **{f"forgets the label {label.decode()!r}": drop_label(label) for label in blackout.LABELS},
}


def suite_passes():
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_blackout)
    with contextlib.redirect_stderr(io.StringIO()):
        return unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite).wasSuccessful()


def main():
    if "--control" in sys.argv:
        # The correct tool, dressed up as a broken one. The checker must report it as missed,
        # which shows that a clean result is not an accident of a broken checker.
        BROKEN.clear()
        BROKEN["control: actually the correct tool"] = real
    if not suite_passes():
        print("The tests fail on the real tool. Fix that first.")
        return 1
    blind = []
    for name, broken in BROKEN.items():
        blackout.blackout = broken
        try:
            caught = not suite_passes()
        finally:
            blackout.blackout = real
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
