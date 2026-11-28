# Sonic Transaction Runner

A small Python utility for sending controlled Solana-compatible native transfers through a configurable RPC endpoint.

## Features

- Configurable RPC endpoint
- Base58 or JSON-array private-key input through `.env`
- Safe dry-run by default
- Explicit `--execute` opt-in required for signed transfers
- Execution is blocked unless the RPC genesis hash matches `EXPECTED_GENESIS_HASH`
- Configurable transfer amount, count and interval
- Waits for `confirmed` commitment before starting the next transfer\n- Stops the batch if on-chain confirmation reports an error or expires
- No secrets stored in the repository

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set your RPC endpoint, wallet key and destination address. Before execution, also set `EXPECTED_GENESIS_HASH` to the exact cluster genesis hash obtained from a trusted source.

## Run

Transfers are dry-run by default. The program does not load or use the private key unless execution is explicitly authorized.

```bash
python3 runner.py
python3 runner.py --dry-run
```

Only add `--execute` when you intentionally want to sign and submit transfers. The configured genesis hash must match the RPC cluster before the wallet balance is queried or any transaction is built:

```bash
python3 runner.py --execute --amount 0.0001 --count 1
```

Optional overrides:

```bash
python3 runner.py --count 5 --interval 30 --amount 0.0001
```

## Security

Never commit your real private key or seed phrase. `.env` is ignored by Git. Omitting `--execute` never submits a transaction, even if a private key is configured. Execution requires `EXPECTED_GENESIS_HASH`; a mismatch aborts before transaction submission. Obtain the expected value independently from the intended cluster's trusted documentation or operator. After submission, the runner waits for `confirmed` commitment using the blockhash validity window. An on-chain error or expired transaction stops the batch; later transfers are not submitted.

## Notes

The RPC layer uses the supported asynchronous `AsyncClient` API from `solana-py`; the removed synchronous `Client` API is not used. This project performs normal signed transactions. It does not include anti-detection, anti-flagging, or platform-evasion logic.

---

## More from SamAlpha1

Before running unfamiliar GitHub or Web3 code, scan the account and its public repositories with **[GitHub Trust Auditor](https://samalpha1.github.io/GitHubTrustAuditor/)**.

Maintained by **[SamAlpha1](https://github.com/SamAlpha1)** · Follow **[@samalpha_ on X](https://x.com/samalpha_)**
