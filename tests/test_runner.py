import argparse
import unittest
from decimal import Decimal

from runner import (\n    positive_decimal, parse_keypair, validate_rpc_url, validate_genesis_hash,\n    confirm_submitted_transaction,\n)


class InputValidationTests(unittest.TestCase):
    def test_positive_decimal_rejects_non_finite_values(self):
        for value in ("NaN", "Infinity", "-Infinity", "0", "-1"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                positive_decimal(value)

    def test_positive_decimal_rejects_sub_lamport_precision(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "9 decimal"):
            positive_decimal("0.0000000001")
        self.assertEqual(positive_decimal("0.000000001"), Decimal("0.000000001"))

    def test_rpc_url_rejects_invalid_authority_and_port(self):
        for value in (
            "https://rpc.example:0",
            "https://rpc.example:65536",
            "https://rpc.example:not-a-port",
            "https://bad host.example",
            "https://[invalid-ipv6",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_rpc_url(value)

    def test_rpc_url_accepts_valid_explicit_port(self):
        self.assertEqual(
            validate_rpc_url("https://rpc.example:443/path?token=secret"),
            "https://rpc.example:443/path?token=secret",
        )

    def test_genesis_hash_must_match_expected_cluster(self):
        validate_genesis_hash("cluster-a", "cluster-a")
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_genesis_hash("cluster-a", "cluster-b")
        with self.assertRaisesRegex(ValueError, "required"):
            validate_genesis_hash("cluster-a", "")

    def test_json_keypair_rejects_non_byte_values(self):
        for value in ('[true]', '[-1]', '[256]', '["1"]', '{}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_keypair(value)


if __name__ == "__main__":
    unittest.main()
