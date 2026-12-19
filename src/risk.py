"""Risk analysis: Monte Carlo simulation, tornado sensitivity and break-even ("what has to be true").

Monte Carlo
-----------
A single NPV hides risk. We redraw the uncertain inputs 10,000 times from
triangular distributions (low / most likely / high, set in assumptions.yaml)
and re-value every option each time. The SAME random draws are used for all
three options ("common random numbers"), so differences between options come
from the options themselves, not from luck in the sampling.

Outputs per option: mean NPV, 5th/50th/95th percentile NPV, probability NPV < 0,
and conditional value-at-risk (the average NPV in the worst 5% of outcomes).

Tornado
-------
Moves one input at a time to its low and high value, holding the rest at base,
to show which assumptions drive the answer, i.e. where management should spend
effort validating before committing money.
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from config import TABLES, discount_rate
from options_model import evaluate_all, metrics, project

INPUTS = {  # yaml key -> multiplier name used in options_model
    "demand_multiplier": "demand", "aov_multiplier": "aov", "food_cost_multiplier": "food_cost",
    "capex_overrun_multiplier": "capex", "ramp_months_multiplier": "ramp",
    "commission_multiplier": "commission", "menu_effect_multiplier": "menu_effect",
}
LABELS = {"demand": "Demand (covers / orders)", "aov": "Average order value", "food_cost": "Food cost %",
          "capex": "Capex overrun", "ramp": "Time to ramp up", "commission": "Aggregator commission",
          "menu_effect": "Menu-engineering gain realised"}


def monte_carlo(cfg: dict, base: dict) -> pd.DataFrame:
    mc = cfg["monte_carlo"]
    rng = np.random.default_rng(cfg["seed"])
    n = mc["n_simulations"]
    draws = {name: rng.triangular(*mc[key], size=n) for key, name in INPUTS.items()}
    rate = discount_rate(cfg["finance"])
    rows = []
    for i in range(n):
        mult = {k: v[i] for k, v in draws.items()}
        for key in cfg["options"]:
            p = project(key, cfg, base, mult)
            rows.append({"sim": i, "option": key, "npv": metrics(p["cash_flow"], rate, p["initial_investment"])["npv"],
                         **mult})
    return pd.DataFrame(rows)


def summarise(sims: pd.DataFrame) -> pd.DataFrame:
    def f(g):
        npv = g["npv"].to_numpy()
        p5 = np.percentile(npv, 5)
        return pd.Series({"mean_npv": npv.mean(), "p5_npv": p5, "p50_npv": np.median(npv),
                          "p95_npv": np.percentile(npv, 95), "prob_npv_negative": (npv < 0).mean(),
                          "cvar5_npv": npv[npv <= p5].mean()})
    return sims.groupby("option").apply(f, include_groups=False)


def tornado(cfg: dict, base: dict) -> pd.DataFrame:
    mc = cfg["monte_carlo"]
    base_res = evaluate_all(cfg, base)
    rows = []
    for key, name in INPUTS.items():
        lo, _, hi = mc[key]
        r_lo, r_hi = evaluate_all(cfg, base, {name: lo}), evaluate_all(cfg, base, {name: hi})
        for opt in cfg["options"]:
            rows.append({"option": opt, "input": LABELS[name], "low_value": lo, "high_value": hi,
                         "npv_at_low": r_lo[opt]["npv"], "npv_at_high": r_hi[opt]["npv"],
                         "base_npv": base_res[opt]["npv"]})
    df = pd.DataFrame(rows)
    df["swing"] = (df["npv_at_high"] - df["npv_at_low"]).abs()
    return df.sort_values(["option", "swing"], ascending=[True, False])


def what_has_to_be_true(cfg: dict, base: dict) -> pd.DataFrame:
    """Break-even values that make NPV exactly zero, one input at a time."""
    rate = discount_rate(cfg["finance"])

    def npv(key, mult):
        p = project(key, cfg, base, mult)
        return metrics(p["cash_flow"], rate, p["initial_investment"])["npv"]

    o = cfg["options"]
    rows = []
    # A: steady-state dine-in covers per day needed
    m = brentq(lambda x: npv("A_second_dine_in", {"demand": x}), 0.3, 2.0)
    rows.append(("A_second_dine_in", "Steady-state dine-in covers/day",
                 o["A_second_dine_in"]["steady_state_covers_per_day"], m * o["A_second_dine_in"]["steady_state_covers_per_day"]))
    m = brentq(lambda x: npv("A_second_dine_in", {"capex": x}), 0.3, 3.0)
    rows.append(("A_second_dine_in", "Maximum capex (INR lakh)", o["A_second_dine_in"]["capex"] / 1e5,
                 m * o["A_second_dine_in"]["capex"] / 1e5))
    # B: orders per day and maximum commission rate
    m = brentq(lambda x: npv("B_cloud_kitchen", {"demand": x}), 0.3, 3.0)
    rows.append(("B_cloud_kitchen", "Steady-state orders/day", o["B_cloud_kitchen"]["steady_state_delivery_per_day"],
                 m * o["B_cloud_kitchen"]["steady_state_delivery_per_day"]))
    c0 = cfg["outlet1"]["aggregator_commission"]
    m = brentq(lambda x: npv("B_cloud_kitchen", {"commission": x}), 0.1, 2.0)
    rows.append(("B_cloud_kitchen", "Maximum aggregator commission %", c0 * 100, m * c0 * 100))
    # C: share of the menu-engineering gain that must be realised
    m = brentq(lambda x: npv("C_optimise_outlet1", {"menu_effect": x}), 0.01, 3.0)
    rows.append(("C_optimise_outlet1", "Share of menu gain realised %", 100, m * 100))
    return pd.DataFrame(rows, columns=["option", "driver", "base_case", "break_even_value"])


def main(cfg, base):
    TABLES.mkdir(parents=True, exist_ok=True)
    sims = monte_carlo(cfg, base)
    summ = summarise(sims)
    tor = tornado(cfg, base)
    wtbt = what_has_to_be_true(cfg, base)
    summ.round(3).to_csv(TABLES / "monte_carlo_summary.csv")
    tor.round(0).to_csv(TABLES / "tornado_sensitivity.csv", index=False)
    wtbt.round(1).to_csv(TABLES / "what_has_to_be_true.csv", index=False)
    return sims, summ, tor, wtbt
