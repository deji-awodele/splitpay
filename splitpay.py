"""SplitPay — split one Stellar payment across a team in a single transaction.

Built for small remote teams and freelancers who get paid as a group and
currently split the money by hand. One transaction, one memo (the invoice
reference), every recipient paid atomically: either everyone is paid or
nobody is. The receipt JSON is the audit trail.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN

from stellar_sdk import Asset, Keypair, Network, Server, StrKey, TransactionBuilder

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
STROOPS = Decimal(10_000_000)  # 1 XLM = 10^7 stroops


@dataclass(frozen=True)
class Recipient:
    name: str
    address: str
    percent: Decimal


def parse_recipients(spec: str) -> list[Recipient]:
    """Parse 'name:ADDRESS:percent,name:ADDRESS:percent' and validate."""
    recipients: list[Recipient] = []
    for part in spec.split(","):
        bits = part.strip().split(":")
        if len(bits) != 3:
            raise ValueError(f"recipient must be name:ADDRESS:percent, got {part!r}")
        name, address, percent = bits
        if not StrKey.is_valid_ed25519_public_key(address):
            raise ValueError(f"invalid Stellar address for {name}: {address}")
        recipients.append(Recipient(name, address, Decimal(percent)))
    total_pct = sum(r.percent for r in recipients)
    if total_pct != 100:
        raise ValueError(f"percents must sum to 100, got {total_pct}")
    if len({r.address for r in recipients}) != len(recipients):
        raise ValueError("duplicate recipient address")
    return recipients


def split_amount(total_xlm: Decimal, recipients: list[Recipient]) -> list[Decimal]:
    """Split exactly to the stroop; rounding remainder goes to the first recipient."""
    total_stroops = int((total_xlm * STROOPS).to_integral_value(rounding=ROUND_DOWN))
    shares = [
        int((Decimal(total_stroops) * r.percent / 100).to_integral_value(rounding=ROUND_DOWN))
        for r in recipients
    ]
    shares[0] += total_stroops - sum(shares)
    return [Decimal(s) / STROOPS for s in shares]


def build_plan(total_xlm: Decimal, recipients: list[Recipient], memo: str) -> dict:
    shares = split_amount(total_xlm, recipients)
    return {
        "total_xlm": str(total_xlm),
        "memo": memo,
        "payments": [
            {"name": r.name, "address": r.address, "percent": str(r.percent),
             "amount_xlm": format(s, "f")}
            for r, s in zip(recipients, shares)
        ],
    }


def execute(plan: dict, secret: str, horizon: str = HORIZON_TESTNET) -> dict:
    server = Server(horizon)
    source = Keypair.from_secret(secret)
    account = server.load_account(source.public_key)
    builder = TransactionBuilder(
        source_account=account,
        network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
        base_fee=100,
    ).add_text_memo(plan["memo"][:28])
    for payment in plan["payments"]:
        builder.append_payment_op(
            destination=payment["address"],
            asset=Asset.native(),
            amount=payment["amount_xlm"],
        )
    tx = builder.set_timeout(60).build()
    tx.sign(source)
    response = server.submit_transaction(tx)
    return {
        **plan,
        "source": source.public_key,
        "tx_hash": response["hash"],
        "ledger": response["ledger"],
        "explorer": f"https://stellar.expert/explorer/testnet/tx/{response['hash']}",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--total", required=True, help="total amount in XLM, e.g. 100")
    parser.add_argument("--recipients", required=True,
                        help="'name:ADDRESS:percent,...' percents must sum to 100")
    parser.add_argument("--memo", default="splitpay", help="invoice reference (max 28 chars)")
    parser.add_argument("--execute", action="store_true",
                        help="actually submit; secret read from SPLITPAY_SECRET env var")
    args = parser.parse_args(argv)

    plan = build_plan(Decimal(args.total), parse_recipients(args.recipients), args.memo)
    if not args.execute:
        print(json.dumps({"dry_run": True, **plan}, indent=2))
        return 0
    secret = os.environ.get("SPLITPAY_SECRET")
    if not secret:
        print("SPLITPAY_SECRET env var is required with --execute", file=sys.stderr)
        return 2
    print(json.dumps(execute(plan, secret), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
