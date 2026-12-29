"""One-command demo: fund fresh testnet accounts and split 100 XLM 60/40.

Generates ephemeral testnet keypairs, funds them via Friendbot, runs a real
SplitPay transaction, and prints the receipt. No secrets are saved.
"""
import json
import urllib.request
from decimal import Decimal

from stellar_sdk import Keypair, Server

from splitpay import HORIZON_TESTNET, Recipient, build_plan, execute


def fund(public_key: str) -> None:
    url = f"https://friendbot.stellar.org/?addr={public_key}"
    req = urllib.request.Request(url, headers={"User-Agent": "splitpay-demo/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()


def balance(server: Server, public_key: str) -> str:
    account = server.accounts().account_id(public_key).call()
    return next(b["balance"] for b in account["balances"] if b["asset_type"] == "native")


def main() -> None:
    server = Server(HORIZON_TESTNET)
    payer, ada, bola = Keypair.random(), Keypair.random(), Keypair.random()
    for kp in (payer, ada, bola):
        fund(kp.public_key)
    plan = build_plan(
        Decimal("100"),
        [Recipient("Ada (design)", ada.public_key, Decimal(60)),
         Recipient("Bola (backend)", bola.public_key, Decimal(40))],
        memo="invoice-2026-001",
    )
    receipt = execute(plan, payer.secret)
    receipt["balances_after_xlm"] = {
        "Ada (design)": balance(server, ada.public_key),
        "Bola (backend)": balance(server, bola.public_key),
    }
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
