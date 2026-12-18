"""Tests for blackout.py.

Every test checks both directions: the secret is hidden AND the text around it survives.
A test that only checked one direction would pass for a tool that hides nothing, or one
that hides everything. check_tests_bite.py proves these tests catch both.
"""

import random
import unittest

import blackout


def hide(text):
    # Looked up on each call, so check_tests_bite.py can swap in broken versions.
    return blackout.blackout(text)


class Labels(unittest.TestCase):
    def test_password_value_hidden_and_rest_kept(self):
        self.assertEqual(hide(b"user=bob password=hunter2 host=db"), b"user=bob password=####### host=db")

    def test_every_label_is_recognised(self):
        for label in (b"password", b"passwd", b"pwd", b"secret", b"token", b"api_key", b"apikey"):
            with self.subTest(label=label):
                self.assertEqual(hide(b"a " + label + b"=s3cr3t b"), b"a " + label + b"=###### b")

    def test_any_letter_case(self):
        self.assertEqual(hide(b"PASSWORD=x1 Token=y2"), b"PASSWORD=## Token=##")

    def test_colon_and_spaces_after_it(self):
        self.assertEqual(hide(b"Password:   hunter2 ok"), b"Password:   ####### ok")

    def test_value_stops_at_the_end_of_the_line(self):
        self.assertEqual(hide(b"secret=abc\nnext line"), b"secret=###\nnext line")

    def test_empty_value_hides_nothing_on_the_next_line(self):
        self.assertEqual(hide(b"password=\nhello"), b"password=\nhello")

    def test_each_byte_of_a_long_letter_is_hidden(self):
        self.assertEqual(hide("token=é ok".encode()), b"token=## ok")


class NearMisses(unittest.TestCase):
    """Things that look secret-shaped but are not, under the rule. Each must survive untouched."""

    def test_names_that_only_start_with_a_label(self):
        for text in (b"password_length=12", b"token_type=bearer", b"secret_santa: yes", b"public_key=abc"):
            with self.subTest(text=text):
                self.assertEqual(hide(text), text)

    def test_label_glued_to_a_word_in_front(self):
        self.assertEqual(hide(b"mypassword=x"), b"mypassword=x")

    def test_a_label_with_no_separator(self):
        self.assertEqual(hide(b"the password is hunter2"), b"the password is hunter2")

    def test_bare_keys_are_outside_the_rule(self):
        # The rule covers values after labels only. A bare key is a known gap, on purpose.
        self.assertEqual(hide(b"key sk-live123 ok"), b"key sk-live123 ok")


class TheRule(unittest.TestCase):
    """Two properties of the rule, checked on thousands of generated texts.

    The Rattle version proves its whole rule for every possible text.
    """

    PIECES = [b"password", b"PWD", b"token", b"api_key", b"=", b":", b" ", b"\t", b"\n", b"\r",
              b"_", b"a", b"Z", b"9", b"#", b"x=y", "é".encode()]

    def generated(self):
        rng = random.Random(20261218)
        for _ in range(3000):
            yield b"".join(rng.choice(self.PIECES) for _ in range(rng.randint(0, 12)))

    def test_same_length_and_each_byte_kept_or_masked(self):
        for text in self.generated():
            out = hide(text)
            self.assertEqual(len(out), len(text), text)
            for a, b in zip(text, out):
                self.assertIn(b, (a, blackout.MASK), text)

    def test_text_with_no_label_is_unchanged(self):
        rng = random.Random(7)
        for _ in range(1000):
            text = bytes(rng.choice(b"abc xyz=:_\n9") for _ in range(rng.randint(0, 30)))
            self.assertEqual(hide(text), text)

    def test_empty_text(self):
        self.assertEqual(hide(b""), b"")


if __name__ == "__main__":
    unittest.main()
