"""Base64: turns any bytes into text made of 64 safe letters, and back.

The rule (standard Base64, RFC 4648, with "=" padding and no line breaks):

- Encoding: every 3 bytes (24 bits) become 4 letters of 6 bits each. The 64 letters are
  A to Z, a to z, 0 to 9, + and /, standing for 0 to 63 in that order. A last group of
  1 or 2 bytes is filled out with zero bits and ends in "==" or "=".
- Decoding accepts exactly what encoding can produce, and nothing else. Anything else is
  "invalid": a length that is not a multiple of 4, a byte that is not a letter, padding
  anywhere but the end, or a last letter whose fill bits are not zero.

This is the same rule the Rattle version proves (its specs/Lib.antt). The standard
library's base64 module is not used, so comparing the halves checks two separate
programs (written by the same AI agent).
"""

import sys

LETTERS = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
PAD = ord("=")
_VALUE = {c: v for v, c in enumerate(LETTERS)}


def encode(data):
    """Takes bytes and returns their Base64 text, as bytes."""
    out = bytearray()
    full = len(data) - len(data) % 3
    for i in range(0, full, 3):
        a, b, c = data[i], data[i + 1], data[i + 2]
        out += bytes((LETTERS[a >> 2], LETTERS[(a & 3) << 4 | b >> 4], LETTERS[(b & 15) << 2 | c >> 6], LETTERS[c & 63]))
    left = len(data) - full
    if left == 1:
        a = data[full]
        out += bytes((LETTERS[a >> 2], LETTERS[(a & 3) << 4], PAD, PAD))
    elif left == 2:
        a, b = data[full], data[full + 1]
        out += bytes((LETTERS[a >> 2], LETTERS[(a & 3) << 4 | b >> 4], LETTERS[(b & 15) << 2], PAD))
    return bytes(out)


def decode(text):
    """Takes Base64 text, as bytes. Returns the bytes it stands for, or None if it is invalid."""
    if len(text) % 4:
        return None
    out = bytearray()
    for i in range(0, len(text), 4):
        w, x, y, z = (_VALUE.get(c) for c in text[i:i + 4])
        last = i + 4 == len(text)
        if last and text[i + 3] == PAD and text[i + 2] == PAD:
            if w is None or x is None or x & 15:
                return None
            out.append(w << 2 | x >> 4)
        elif last and text[i + 3] == PAD:
            if w is None or x is None or y is None or y & 3:
                return None
            out += bytes((w << 2 | x >> 4, (x & 15) << 4 | y >> 2))
        else:
            if w is None or x is None or y is None or z is None:
                return None
            out += bytes((w << 2 | x >> 4, (x & 15) << 4 | y >> 2, (y & 3) << 6 | z))
    return bytes(out)


def main(argv):
    if len(argv) != 2 or argv[1] not in ("encode", "decode"):
        sys.stderr.write("usage: python3 b64.py encode|decode < input > output\n")
        return 2
    data = sys.stdin.buffer.read()
    if argv[1] == "encode":
        sys.stdout.buffer.write(encode(data))
        return 0
    result = decode(data)
    if result is None:
        sys.stderr.write("invalid\n")
        return 1
    sys.stdout.buffer.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
