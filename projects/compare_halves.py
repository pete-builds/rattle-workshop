"""Runs the Python half and the Rattle half on the same random texts and compares them.

The two halves were written separately, one checked by tests and one proved. If they
follow the same rule, their outputs are identical, byte for byte, on every text.

Run inside the workshop, from /work, after building the Rattle program:
    (cd blackout-rattle && bazel build //cli:cli)
    python3 compare_halves.py            # the real comparison
    python3 compare_halves.py --control  # a deliberately wrong Python half: must disagree
"""

import random
import subprocess
import sys

sys.path.insert(0, "blackout-python")
import blackout  # noqa: E402

RATTLE = "blackout-rattle/bazel-bin/cli/cli"
PIECES = [b"password", b"PassWord", b"passwd", b"PWD", b"secret", b"token", b"TOKEN", b"api_key", b"apikey",
          b"=", b":", b" ", b"  ", b"\t", b"\n", b"\r", b"_", b"-", b"a", b"Z", b"9", b"#", b"x=y",
          "é".encode(), b"\x00", b"\xff"]


def texts(count, seed):
    rng = random.Random(seed)
    for _ in range(count):
        parts = [rng.choice(PIECES) if rng.random() < 0.8 else bytes([rng.randrange(256)])
                 for _ in range(rng.randint(0, 16))]
        yield b"".join(parts)


def main():
    python_half = blackout.blackout
    if "--control" in sys.argv:
        saved = blackout.LABELS
        blackout.LABELS = tuple(label for label in saved if label != b"token")
    disagree = 0
    count = 0
    for text in texts(3000, 20261218):
        count += 1
        rattle_out = subprocess.run([RATTLE], input=text, capture_output=True, check=True).stdout
        if rattle_out != python_half(text):
            disagree += 1
            if disagree <= 3:
                print(f"differ on {text!r}:\n  python {python_half(text)!r}\n  rattle {rattle_out!r}")
    print(f"{count} texts, {disagree} disagreements")
    return 1 if disagree else 0


if __name__ == "__main__":
    sys.exit(main())
