# SplitPay

Split one Stellar payment across a whole team in a **single atomic
transaction** — everyone is paid, or nobody is.

## Who it is for

Small remote teams and freelancer collectives who get paid as a group (one
client invoice, several contributors) and currently split the money by hand,
one transfer at a time, with no shared proof of who got what. SplitPay takes
the total, each person's percentage, and the invoice reference, then pays
everyone in one transaction with that reference as the memo. The printed
receipt JSON — amounts, addresses, transaction hash, explorer link — is the
audit trail the whole team can check.

## What it does

- Validates recipient addresses and that percentages sum to exactly 100.
- Splits to the stroop (1 XLM = 10,000,000 stroops); rounding remainder goes
  to the first recipient, so the parts always sum to the total.
- Dry-run by default: prints the payment plan, submits nothing.
- With `--execute`, builds one multi-operation payment transaction on Stellar
  testnet, signs it with a secret from the `SPLITPAY_SECRET` environment
  variable (never a CLI argument, never committed), submits it, and prints
  the receipt.

## How to run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt

# One-command demo: funds fresh testnet accounts via Friendbot, splits
# 100 XLM 60/40 between two teammates, prints the receipt + balances.
.venv/bin/python demo.py

# Dry-run your own split (submits nothing):
.venv/bin/python splitpay.py --total 100 --memo invoice-2026-001 \
  --recipients "ada:G...:60,bola:G...:40"

# Tests:
.venv/bin/python -m pytest -q
```

## Verified testnet demo

Ran live on 29 Dec 2026: 100 XLM split 60/40 in one transaction,
memo `invoice-2026-001`.

- Tx hash: `62c00b6714c5cdbc84a6d0565f534242d1d597b9e7b55336e84aa53b6a8fdd7d`
- Explorer: https://stellar.expert/explorer/testnet/tx/62c00b6714c5cdbc84a6d0565f534242d1d597b9e7b55336e84aa53b6a8fdd7d
- Full receipt: `demo-receipt.json`

## Status / honesty box

Testnet only for now; native XLM only (stablecoin assets like USDC are the
obvious next step, as is a mainnet switch behind an explicit flag). No web
UI yet — the CLI and receipt JSON are the product surface. Built during the
Stellar Hacks: Full Orbit submission window (14–29 Dec 2026).
