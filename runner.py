#!/usr/bin/env python3
"""Controlled transaction runner for Solana-compatible RPC networks."""

from __future__ import annotations

import argparse
import json
import os
import time
from decimal import Decimal, InvalidOperation

from dotenv import load_dotenv
from solana.rpc.api import Client
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer
from solders.transaction import Transaction

LAMPORTS_PER_SOL = 1_000_000_000


def parse_keypair(raw: str) -> Keypair:
    value = raw.strip()
    if not value:
        raise ValueError("SOLANA_PRIVATE_KEY is empty")
    if value.startswith("["):
        numbers = json.loads(value)
        if not isinstance(numbers, list):
            raise ValueError("JSON private key must be an array")
        return Keypair.from_bytes(bytes(int(x) for x in numbers))
    return Keypair.from_base58_string(value)


def positive_decimal(value: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("invalid decimal amount") from exc
    if amount <= 0:
        raise argparse.ArgumentTypeError("amount must be positive")
    return amount


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Send controlled native transfers")
    parser.add_argument("--amount", type=positive_decimal, default=Decimal(os.getenv("AMOUNT_SOL", "0.0001")))
    parser.add_argument("--count", type=int, default=int(os.getenv("COUNT", "1")))
    parser.add_argument("--interval", type=float, default=float(os.getenv("INTERVAL_SECONDS", "20")))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1")
    if args.interval < 0:
        parser.error("--interval cannot be negative")

    rpc_url = os.getenv("RPC_URL", "").strip()
    destination = os.getenv("DESTINATION_ADDRESS", "").strip()
    private_key = os.getenv("SOLANA_PRIVATE_KEY", "").strip()

    if not rpc_url:
        raise SystemExit("RPC_URL is required in .env")
    if not destination:
        raise SystemExit("DESTINATION_ADDRESS is required in .env")

    to_pubkey = Pubkey.from_string(destination)
    lamports = int(args.amount * LAMPORTS_PER_SOL)
    if lamports <= 0:
        raise SystemExit("amount is below one lamport")

    if args.dry_run and not private_key:
        print(f"dry-run: rpc={rpc_url}")
        print(f"dry-run: destination={to_pubkey}")
        print(f"dry-run: amount={args.amount} SOL, count={args.count}, interval={args.interval}s")
        return 0

    keypair = parse_keypair(private_key)
    client = Client(rpc_url)
    balance = client.get_balance(keypair.pubkey()).value
    print(f"wallet={keypair.pubkey()} balance={Decimal(balance) / LAMPORTS_PER_SOL} SOL")

    if args.dry_run:
        print(f"dry-run: would send {args.amount} SOL to {to_pubkey} x {args.count}")
        return 0

    required = lamports * args.count
    if balance < required:
        raise SystemExit("wallet balance is below the requested transfer total (fees not included)")

    for index in range(args.count):
        blockhash = client.get_latest_blockhash().value.blockhash
        instruction = transfer(
            TransferParams(
                from_pubkey=keypair.pubkey(),
                to_pubkey=to_pubkey,
                lamports=lamports,
            )
        )
        tx = Transaction.new_signed_with_payer(
            [instruction],
            keypair.pubkey(),
            [keypair],
            blockhash,
        )
        result = client.send_transaction(tx)
        print(f"[{index + 1}/{args.count}] signature={result.value}")
        if index + 1 < args.count and args.interval:
            time.sleep(args.interval)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
