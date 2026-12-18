"""Blackout: hides passwords and keys in text.

The rule, in one line:
    Every character of a secret becomes #, and every other character stays exactly as it was.

What counts as a secret is deliberately narrow, so that the rule can be checked exactly:

1. The value after a secret label. A label is one of LABELS, in any letter case, directly
   followed by "=" or ":", and not glued to a letter, digit or underscore in front.
   Spaces and tabs after the "=" or ":" are skipped. The value is the next run of
   characters up to a space, tab, newline or the end of the text.
2. A key with a known prefix (one of PREFIXES, exact case), not glued to a letter, digit
   or underscore in front. The whole key, prefix included, up to a space, tab, newline
   or the end of the text.

Anything else is left alone, even if a person would call it secret. See README.md.
"""

import sys

MASK = "#"
LABELS = ("password", "passwd", "pwd", "secret", "token", "api_key", "apikey")
PREFIXES = ("sk-", "ghp_", "xoxb-", "AKIA")
SEPARATORS = "=:"
BLANKS = " \t"
ENDS = " \t\r\n"


def _is_word_char(ch):
    return ch.isascii() and (ch.isalnum() or ch == "_")


def _secret_after_label(text, i):
    """If a label starts at i, return the (start, end) of its value. Otherwise None."""
    for label in LABELS:
        end_of_label = i + len(label)
        if text[i:end_of_label].lower() == label and text[end_of_label:end_of_label + 1] in tuple(SEPARATORS):
            start = end_of_label + 1
            while start < len(text) and text[start] in BLANKS:
                start += 1
            end = start
            while end < len(text) and text[end] not in ENDS:
                end += 1
            return start, end
    return None


def _key_with_prefix(text, i):
    """If a known key starts at i, return its (start, end). Otherwise None."""
    for prefix in PREFIXES:
        if text.startswith(prefix, i):
            end = i
            while end < len(text) and text[end] not in ENDS:
                end += 1
            return i, end
    return None


def blackout(text):
    out = list(text)
    i = 0
    while i < len(text):
        if i == 0 or not _is_word_char(text[i - 1]):
            found = _secret_after_label(text, i) or _key_with_prefix(text, i)
            if found:
                start, end = found
                for k in range(start, end):
                    out[k] = MASK
                i = max(end, i + 1)
                continue
        i += 1
    return "".join(out)


if __name__ == "__main__":
    sys.stdout.write(blackout(sys.stdin.read()))
