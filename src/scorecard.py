"""Weighted decision scorecard: combines financial results with management judgement.

NPV alone does not make a decision. A board also cares about how much capital is
at risk, how fast it comes back, and whether the team can actually execute.
Quantitative criteria are rescaled to 1-5 across the options (best = 5, worst = 1);
qualitative scores and their reasons come from assumptions.yaml.
"""
import pandas as pd

from config import TABLES


def _scale(values: pd.Series, higher_is_better: bool) -> pd.Series:
    lo, hi = values.min(), values.max()
    if hi == lo:
        return pd.Series(3.0, index=values.index)
    s = (values - lo) / (hi - lo)
    return 1 + 4 * (s if higher_is_better else 1 - s)


def build(cfg: dict, base_results: dict, mc_summary: pd.DataFrame) -> pd.DataFrame:
    opts = list(cfg["options"])
    raw = pd.DataFrame({
        "expected_npv": mc_summary.loc[opts, "mean_npv"],
        "downside_risk": mc_summary.loc[opts, "prob_npv_negative"],
        "capital_required": pd.Series({k: base_results[k]["initial_investment"] for k in opts}),
        "payback": pd.Series({k: base_results[k]["payback_months"] for k in opts}),
    })
    scores = pd.DataFrame({
        "expected_npv": _scale(raw["expected_npv"], True),
        "downside_risk": _scale(raw["downside_risk"], False),
        "capital_required": _scale(raw["capital_required"], False),
        "payback": _scale(raw["payback"], False),
    })
    for crit in ("strategic_growth", "execution_simplicity"):
        scores[crit] = pd.Series({k: cfg["scorecard"]["qualitative"][k][crit] for k in opts})
    w = pd.Series(cfg["scorecard"]["weights"])
    scores["weighted_total"] = (scores[w.index] * w).sum(axis=1)
    scores.index = [cfg["options"][k]["label"] for k in opts]
    scores.round(2).to_csv(TABLES / "decision_scorecard.csv")
    return scores
