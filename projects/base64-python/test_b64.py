"""Tests for b64.py.

They check both directions: what the encoder writes, and what the decoder accepts and
refuses. Round trip alone is not enough: an "encoder" that returns its input unchanged,
with a "decoder" that does the same, passes every round-trip test. check_tests_bite.py
proves these tests catch that, and other broken versions.
"""

import random
import unittest

import b64


def enc(data):
    # Looked up on each call, so check_tests_bite.py can swap in broken versions.
    return b64.encode(data)


def dec(text):
    return b64.decode(text)


ALPHABET = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

# The examples from RFC 4648, section 10.
RFC_EXAMPLES = [(b"", b""), (b"f", b"Zg=="), (b"fo", b"Zm8="), (b"foo", b"Zm9v"),
                (b"foob", b"Zm9vYg=="), (b"fooba", b"Zm9vYmE="), (b"foobar", b"Zm9vYmFy")]


class Examples(unittest.TestCase):
    def test_rfc_examples_encode(self):
        for data, text in RFC_EXAMPLES:
            with self.subTest(data=data):
                self.assertEqual(enc(data), text)

    def test_rfc_examples_decode(self):
        for data, text in RFC_EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(dec(text), data)

    def test_0_1_2_3_bytes(self):
        self.assertEqual(enc(b""), b"")
        self.assertEqual(enc(b"\x00"), b"AA==")
        self.assertEqual(enc(b"\x00\x00"), b"AAA=")
        self.assertEqual(enc(b"\x00\x00\x00"), b"AAAA")
        self.assertEqual(enc(b"\xff"), b"/w==")
        self.assertEqual(enc(b"\xff\xff"), b"//8=")
        self.assertEqual(enc(b"\xff\xff\xff"), b"////")
        self.assertEqual(dec(b"/w=="), b"\xff")
        self.assertEqual(dec(b"//8="), b"\xff\xff")
        self.assertEqual(dec(b"////"), b"\xff\xff\xff")

    def test_each_letter_stands_for_its_number(self):
        # Three bytes whose 6-bit pieces are v, v, v, v encode to that letter four times.
        for v, letter in enumerate(ALPHABET):
            with self.subTest(letter=chr(letter)):
                n = v << 18 | v << 12 | v << 6 | v
                data = n.to_bytes(3, "big")
                self.assertEqual(enc(data), bytes([letter]) * 4)
                self.assertEqual(dec(bytes([letter]) * 4), data)

    def test_every_byte_value_alone_and_together(self):
        everything = bytes(range(256))
        for data in [bytes([b]) for b in range(256)] + [everything, everything[::-1]]:
            with self.subTest(data=data[:4]):
                text = enc(data)
                self.assertEqual(dec(text), data)
                self.assertEqual(len(text), 4 * ((len(data) + 2) // 3))


class Refused(unittest.TestCase):
    """Texts that are not an encoding of anything. The decoder must return None, and not crash."""

    def refused(self, *texts):
        for text in texts:
            with self.subTest(text=text):
                self.assertIsNone(dec(text))

    def test_wrong_length(self):
        self.refused(b"Z", b"Zg", b"Zg=", b"Zm9", b"Zm9vY", b"Zm9vYg=")

    def test_bad_padding(self):
        self.refused(b"====", b"Z===", b"=g==", b"Zg=a", b"Zm=v", b"Zg==Zg==", b"Zm8=Zm9v", b"Zm9v====")

    def test_bad_characters(self):
        self.refused(b"Zm9*", b"Zm9v\n", b" Zm9", b"Zm9-", b"Zm9_", b"Zm9\xff", b"Zm9\x00", b"Zm\xc3\xa9")

    def test_fill_bits_must_be_zero(self):
        # "Zg==" is f. "Zh==" has a 1 in the bits that fill out its last letter, so no encoder writes it.
        self.refused(b"Zh==", b"Zv==", b"Zm9=", b"Zm/=", b"AB==", b"AAB=")
        self.assertEqual(dec(b"Zg=="), b"f")
        self.assertEqual(dec(b"Zm8="), b"fo")


class TheRule(unittest.TestCase):
    """The three promises, checked on thousands of generated inputs.

    The Rattle version proves them for every possible input.
    """

    def random_bytes(self, rng):
        return bytes(rng.randrange(256) for _ in range(rng.randint(0, 40)))

    def test_round_trip(self):
        rng = random.Random(20261218)
        for _ in range(2000):
            data = self.random_bytes(rng)
            self.assertEqual(dec(enc(data)), data, data)

    def test_letters_padding_and_length(self):
        rng = random.Random(1)
        for _ in range(2000):
            data = self.random_bytes(rng)
            text = enc(data)
            self.assertEqual(len(text), 4 * ((len(data) + 2) // 3), data)
            body = text.rstrip(b"=")
            self.assertTrue(all(c in ALPHABET for c in body), text)
            self.assertLessEqual(len(text) - len(body), 2, text)

    def test_decoder_accepts_only_what_the_encoder_writes(self):
        # Short texts made of letters and "=". Whatever the decoder accepts must be exactly
        # what the encoder writes for the result, so it accepts no second spelling of anything.
        rng = random.Random(2)
        pieces = ALPHABET + b"=" * 8
        accepted = 0
        for _ in range(20000):
            text = bytes(rng.choice(pieces) for _ in range(rng.choice((4, 8))))
            data = dec(text)
            if data is not None:
                accepted += 1
                self.assertEqual(enc(data), text)
        self.assertGreater(accepted, 1000)  # the check above really ran

    def test_decoder_never_crashes(self):
        rng = random.Random(3)
        for _ in range(5000):
            text = bytes(rng.randrange(256) for _ in range(rng.randint(0, 16)))
            result = dec(text)
            self.assertTrue(result is None or isinstance(result, bytes))


if __name__ == "__main__":
    unittest.main()
