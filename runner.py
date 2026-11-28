#!/usr/bin/env python3
"""Controlled transaction runner for Solana-compatible RPC networks."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
from urllib.parse import urlsplit
from decimal import Decimal, InvalidOperation

from dotenv import load_dotenv
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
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
        if not isinstance(numbers, list) or any(type(x) is not int or not 0 <= x <= 255 for x in numbers):
            raise ValueError("JSON private key must be an array of byte values (0-255)")
        return Keypair.from_bytes(bytes(numbers))
    return Keypair.from_base58_string(value)


def validate_rpc_url(value: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("RPC_URL must be an absolute HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("RPC_URL must not contain embedded credentials")
    if parsed.fragment:
        raise ValueError("RPC_URL must not contain a URL fragment")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("RPC_URL contains an invalid port or host") from exc
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("RPC_URL port must be between 1 and 65535")
    if any(char.isspace() for char in parsed.netloc):
        raise ValueError("RPC_URL host must not contain whitespace")
    return value.strip()


def validate_genesis_hash(actual: str, expected: str) -> None:
    if not isinstance(expected, str) or not expected.strip():
        raise ValueError("EXPECTED_GENESIS_HASH is required for execution")
    if actual != expected.strip():
        raise ValueError("RPC cluster genesis hash does not match EXPECTED_GENESIS_HASH")


def positive_decimal(value: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("invalid decimal amount") from exc
    if not amount.is_finite() or amount <= 0:
        raise argparse.ArgumentTypeError("amount must be a finite positive decimal")
    if amount * LAMPORTS_PER_SOL != (amount * LAMPORTS_PER_SOL).to_integral_value():
        raise argparse.ArgumentTypeError("amount supports at most 9 decimal places (one lamport)")
    return amount


async def confirm_submitted_transaction(client: AsyncClient, signature, last_valid_block_height: int) -> None:
    response = await client.confirm_transaction(
        signature,
        commitment=Confirmed,
        last_valid_block_height=last_valid_block_height,
    )
    statuses = response.value
    status = statuses[0] if statuses else None
    if status is None:
        raise RuntimeError(f"transaction confirmation status unavailable: {signature}")
    if status.err is not None:
        raise RuntimeError(f"transaction failed on-chain: {status.err}")


async def execute_transfers(rpc_url: str, keypair: Keypair, to_pubkey: Pubkey, args: argparse.Namespace, lamports: int, expected_genesis_hash: str) -> None:
    async with AsyncClient(rpc_url) as client:
        actual_genesis_hash = (await client.get_genesis_hash()).value
        try:
            validate_genesis_hash(actual_genesis_hash, expected_genesis_hash)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(f"cluster_genesis_hash={actual_genesis_hash}")
        balance = (await client.get_balance(keypair.pubkey())).value
        print(f"wallet={keypair.pubkey()} balance={Decimal(balance) / LAMPORTS_PER_SOL} SOL")

        required = lamports * args.count
        if balance < required:
            raise SystemExit("wallet balance is below the requested transfer total (fees not included)")

        for index in range(args.count):
            latest_blockhash = (await client.get_latest_blockhash()).value\n            blockhash = latest_blockhash.blockhash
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
            result = await client.send_transaction(tx)
            print(f"[{index + 1}/{args.count}] signature={result.value}")
            if index + 1 < args.count and args.interval:
                await asyncio.sleep(args.interval)


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Send controlled Solana-compatible native transfers")
    parser.add_argument("--amount", type=positive_decimal, default=Decimal(os.getenv("AMOUNT_SOL", "0.0001")))
    parser.add_argument("--count", type=int, default=int(os.getenv("COUNT", "1")))
    parser.add_argument("--interval", type=float, default=float(os.getenv("INTERVAL_SECONDS", "20")))
    parser.add_argument("--dry-run", action="store_true", help="Explicitly request a dry run (the default).")
    parser.add_argument("--execute", action="store_true", help="Authorize signed transfers; never enabled by default.")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1")
    if not math.isfinite(args.interval) or args.interval < 0:
        parser.error("--interval must be finite and cannot be negative")
    if not args.amount.is_finite() or args.amount <= 0 or args.amount * LAMPORTS_PER_SOL != (args.amount * LAMPORTS_PER_SOL).to_integral_value():
        parser.error("--amount must be finite, positive, and representable in whole lamports (up to 9 decimals)")
    if args.execute and args.dry_run:
        parser.error("--execute and --dry-run cannot be used together")

    rpc_url = os.getenv("RPC_URL", "").strip()
    destination = os.getenv("DESTINATION_ADDRESS", "").strip()
    private_key = os.getenv("SOLANA_PRIVATE_KEY", "").strip()

    if not rpc_url:
        raise SystemExit("RPC_URL is required in .env")
    try:
        rpc_url = validate_rpc_url(rpc_url)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not destination:
        raise SystemExit("DESTINATION_ADDRESS is required in .env")

    to_pubkey = Pubkey.from_string(destination)
    lamports = int(args.amount * LAMPORTS_PER_SOL)
    if lamports <= 0:
        raise SystemExit("amount is below one lamport")

    if not args.execute:
        parsed_rpc = urlsplit(rpc_url)
        safe_rpc = f"{parsed_rpc.scheme}://{parsed_rpc.hostname}" + (f":{parsed_rpc.port}" if parsed_rpc.port else "")
        print(f"dry-run: rpc={safe_rpc} (path and query redacted)")
        print(f"dry-run: destination={to_pubkey}")
        print(f"dry-run: amount={args.amount} SOL, count={args.count}, interval={args.interval}s")
        print("dry-run only: pass --execute to authorize signed transfers")
        return 0

    expected_genesis_hash = os.getenv("EXPECTED_GENESIS_HASH", "").strip()
    if not expected_genesis_hash:
        raise SystemExit("EXPECTED_GENESIS_HASH is required when --execute is used")
    keypair = parse_keypair(private_key)
    asyncio.run(execute_transfers(rpc_url, keypair, to_pubkey, args, lamports, expected_genesis_hash))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
