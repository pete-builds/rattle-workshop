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
        self.assertEqual(hide("user=bob password=hunter2 host=db"), "user=bob password=####### host=db")

    def test_every_label_is_recognised(self):
        for label in ("password", "passwd", "pwd", "secret", "token", "api_key", "apikey"):
            with self.subTest(label=label):
                self.assertEqual(hide(f"a {label}=s3cr3t b"), f"a {label}=###### b")

    def test_any_letter_case(self):
        self.assertEqual(hide("PASSWORD=x1 Token=y2"), "PASSWORD=## Token=##")

    def test_colon_and_spaces_after_it(self):
        self.assertEqual(hide("Password:   hunter2 ok"), "Password:   ####### ok")

    def test_value_stops_at_the_end_of_the_line(self):
        self.assertEqual(hide("secret=abc\nnext line"), "secret=###\nnext line")

    def test_empty_value_hides_nothing_on_the_next_line(self):
        self.assertEqual(hide("password=\nhello"), "password=\nhello")


class Prefixes(unittest.TestCase):
    def test_each_known_key_is_hidden_whole(self):
        for key in ("sk-abc123", "ghp_ZZZ999", "xoxb-1-2-3", "AKIAIOSFODNN7EXAMPLE"):
            with self.subTest(key=key):
                self.assertEqual(hide(f"key is {key} ok"), "key is " + "#" * len(key) + " ok")

    def test_prefix_case_is_exact(self):
        self.assertEqual(hide("akiaLOWER Ghp_x"), "akiaLOWER Ghp_x")


class NearMisses(unittest.TestCase):
    """Things that look secret-shaped but are not, under the rule. Each must survive untouched."""

    def test_names_that_only_start_with_a_label(self):
        for text in ("password_length=12", "token_type=bearer", "secret_santa: yes", "public_key=abc"):
            with self.subTest(text=text):
                self.assertEqual(hide(text), text)

    def test_label_glued_to_a_word_in_front(self):
        self.assertEqual(hide("mypassword=x"), "mypassword=x")

    def test_prefix_glued_to_a_word_in_front(self):
        self.assertEqual(hide("disk-usage task_sk-1"), "disk-usage task_sk-1")

    def test_words_that_merely_contain_a_prefix(self):
        self.assertEqual(hide("skip-this ask-me"), "skip-this ask-me")


class TheRule(unittest.TestCase):
    """The one-line rule, checked on thousands of generated texts.

    These are the same two promises the Rattle version proves for every possible text.
    """

    PIECES = ["password", "PWD", "token", "api_key", "sk-", "ghp_", "AKIA", "=", ":", " ", "\t", "\n",
              "_", "a", "Z", "9", "#", "x=y", "é"]

    def generated(self):
        rng = random.Random(20261218)
        for _ in range(3000):
            yield "".join(rng.choice(self.PIECES) for _ in range(rng.randint(0, 12)))

    def test_same_length_and_each_character_kept_or_masked(self):
        for text in self.generated():
            out = hide(text)
            self.assertEqual(len(out), len(text), text)
            for a, b in zip(text, out):
                self.assertIn(b, (a, blackout.MASK), text)

    def test_text_with_no_label_or_prefix_is_unchanged(self):
        rng = random.Random(7)
        for _ in range(1000):
            text = "".join(rng.choice("abc xyz=:_\n9") for _ in range(rng.randint(0, 30)))
            self.assertEqual(hide(text), text)

    def test_empty_text(self):
        self.assertEqual(hide(""), "")


if __name__ == "__main__":
    unittest.main()
