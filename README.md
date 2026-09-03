# Sonic Transaction Runner

A small Python utility for sending controlled Solana-compatible native transfers through a configurable RPC endpoint.

## Features

- Configurable RPC endpoint
- Base58 or JSON-array private-key input through `.env`
- Dry-run mode
- Configurable transfer amount, count and interval
- Transaction signature logging
- No secrets stored in the repository

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set your RPC endpoint, wallet key and destination address.

## Run

```bash
python3 runner.py --dry-run
python3 runner.py
```

Optional overrides:

```bash
python3 runner.py --count 5 --interval 30 --amount 0.0001
```

## Security

Never commit your real private key or seed phrase. `.env` is ignored by Git.

## Notes

This project performs normal signed transactions. It does not include anti-detection, anti-flagging, or platform-evasion logic.

---

## More from SamAlpha1

Before running unfamiliar GitHub or Web3 code, scan the account and its public repositories with **[GitHub Trust Auditor](https://samalpha1.github.io/GitHubTrustAuditor/)**.

Maintained by **[SamAlpha1](https://github.com/SamAlpha1)** · Follow **[@samalpha_ on X](https://x.com/samalpha_)**
