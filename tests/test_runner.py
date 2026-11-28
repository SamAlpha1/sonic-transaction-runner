import argparse
import unittest
from decimal import Decimal

from runner import positive_decimal, parse_keypair, validate_rpc_url


class InputValidationTests(unittest.TestCase):
    def test_positive_decimal_rejects_non_finite_values(self):
        for value in ("NaN", "Infinity", "-Infinity", "0", "-1"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                positive_decimal(value)

    def test_positive_decimal_rejects_sub_lamport_precision(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "9 decimal"):
            positive_decimal("0.0000000001")
        self.assertEqual(positive_decimal("0.000000001"), Decimal("0.000000001"))

    def test_json_keypair_rejects_non_byte_values(self):
        for value in ('[true]', '[-1]', '[256]', '["1"]', '{}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_keypair(value)


if __name__ == "__main__":
    unittest.main()
