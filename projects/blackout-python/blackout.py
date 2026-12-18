"""Blackout: hides passwords and keys in text.

The rule, in one line:
    Every byte of a secret becomes #, and every other byte stays exactly as it was.

A secret is the value after a label, and nothing else:

- A label is one of LABELS, in any letter case, directly followed by "=" or ":",
  and not glued to a letter, digit or underscore in front.
- Spaces and tabs after the "=" or ":" are skipped.
- The value is the next run of bytes up to a space, tab, line feed, carriage return
  or the end of the text.

This is the same rule the Rattle version proves. It works on bytes, as the Rattle
version does, so a letter like "é" (two bytes) inside a secret becomes "##".
Anything else is left alone, even if a person would call it secret. See README.md.
"""

import sys

MASK = ord("#")
LABELS = (b"password", b"passwd", b"pwd", b"secret", b"token", b"api_key", b"apikey")
SEPARATORS = b"=:"
BLANKS = b" \t"
ENDS = b" \t\r\n"


def _is_word_byte(b):
    return (48 <= b <= 57) or (65 <= b <= 90) or (97 <= b <= 122) or b == ord("_")


def _secret_after_label(text, i):
    """If a label starts at i, return the (start, end) of its value. Otherwise None."""
    for label in LABELS:
        end_of_label = i + len(label)
        if end_of_label < len(text) and text[i:end_of_label].lower() == label and text[end_of_label] in SEPARATORS:
            start = end_of_label + 1
            while start < len(text) and text[start] in BLANKS:
                start += 1
            end = start
            while end < len(text) and text[end] not in ENDS:
                end += 1
            return start, end
    return None


def blackout(text):
    """Takes bytes and returns bytes of the same length."""
    out = bytearray(text)
    i = 0
    while i < len(text):
        if i == 0 or not _is_word_byte(text[i - 1]):
            found = _secret_after_label(text, i)
            if found:
                start, end = found
                for k in range(start, end):
                    out[k] = MASK
                i = max(end, i + 1)
                continue
        i += 1
    return bytes(out)


if __name__ == "__main__":
    sys.stdout.buffer.write(blackout(sys.stdin.buffer.read()))
