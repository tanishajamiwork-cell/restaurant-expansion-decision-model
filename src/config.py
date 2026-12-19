"""Loads assumptions.yaml and derives the discount rate.

Keeping every input in one YAML file means the model has no "magic numbers"
hidden in code: change an assumption, re-run, and every table and chart updates.
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
TABLES = OUT / "tables"

DAYS_PER_MONTH = 365 / 12


def load(path: Path = ROOT / "assumptions.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def discount_rate(fin: dict) -> float:
    """Cost of equity via CAPM plus a size/illiquidity premium.

    r = Rf + beta * ERP + small-business premium

    The business is assumed to be equity-funded (owner's money), so the cost of
    equity is the right hurdle rate. A small private restaurant is riskier and
    far less liquid than a listed company, which is why we add a premium on top
    of plain CAPM.
    """
    return fin["risk_free"] + fin["beta"] * fin["equity_risk_premium"] + fin["size_illiquidity_premium"]


def monthly_rate(annual: float) -> float:
    return (1 + annual) ** (1 / 12) - 1
