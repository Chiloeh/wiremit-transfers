import unittest

from fees import calculate_fee


class FeeTests(unittest.TestCase):
    def test_required_examples_in_cents(self):
        for amount, expected in [(1000, 200), (5000, 200), (6667, 200),
                                 (10000, 300), (100000, 3000)]:
            with self.subTest(amount=amount):
                self.assertEqual(calculate_fee(amount), expected)

    def test_rounding_either_side_of_half_a_cent(self):
        self.assertEqual(calculate_fee(10049), 301)
        self.assertEqual(calculate_fee(10050), 302)
