from decimal import Decimal

import pytest
from stellar_sdk import Keypair

from splitpay import Recipient, build_plan, parse_recipients, split_amount

A, B, C = (Keypair.random().public_key for _ in range(3))


def test_parse_and_validate():
    rs = parse_recipients(f"ada:{A}:60,bola:{B}:40")
    assert [r.percent for r in rs] == [Decimal(60), Decimal(40)]


def test_percents_must_sum_to_100():
    with pytest.raises(ValueError):
        parse_recipients(f"ada:{A}:60,bola:{B}:30")


def test_invalid_address_rejected():
    with pytest.raises(ValueError):
        parse_recipients("ada:not-an-address:100")


def test_split_is_exact_to_the_stroop():
    rs = [Recipient("a", A, Decimal("33.33")), Recipient("b", B, Decimal("33.33")),
          Recipient("c", C, Decimal("33.34"))]
    shares = split_amount(Decimal("10"), rs)
    assert sum(shares) == Decimal("10")


def test_plan_amounts():
    plan = build_plan(Decimal("100"),
                      [Recipient("ada", A, Decimal(60)), Recipient("bola", B, Decimal(40))],
                      "invoice-1")
    assert [p["amount_xlm"] for p in plan["payments"]] == ["60", "40"]
