"""Loads assumptions.yaml and works out the discount rate.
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
    """Cost of equity via CAPM plus a size/illiquidity premium."""
    return fin["risk_free"] + fin["beta"] * fin["equity_risk_premium"] + fin["size_illiquidity_premium"]


def monthly_rate(annual: float) -> float:
    return (1 + annual) ** (1 / 12) - 1
