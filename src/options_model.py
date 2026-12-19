"""Monthly cash-flow model for the three strategic options, and investment metrics.

Each option is valued on its INCREMENTAL cash flows: the cash the business
gains (or loses) because of the decision, compared with doing nothing. That is
why cannibalisation (Outlet 1 orders that move to the new site) is subtracted.

Timeline: month 0 = investment; months 1-60 = operations; month 60 also
returns the security deposit and the equipment's salvage value.

Simplifications (stated so they can be challenged):
  * Tax losses in the early months are used against Outlet 1's profits, so a
    loss creates a tax saving in the same month.
  * Working capital is ignored: restaurants are paid on the day but pay
    suppliers on credit, so working capital is small or even negative.
  * Prices and costs are in today's rupees (no inflation), so the discount
    rate is applied to real cash flows.
"""
import numpy as np
from scipy.optimize import brentq

from config import DAYS_PER_MONTH, discount_rate, monthly_rate

NEUTRAL = {"demand": 1.0, "aov": 1.0, "food_cost": 1.0, "capex": 1.0,
           "ramp": 1.0, "commission": 1.0, "menu_effect": 1.0}


def ramp_curve(months: int, ramp_months: float, start_pct: float) -> np.ndarray:
    """Share of steady-state demand reached in each month (linear ramp)."""
    m = np.arange(1, months + 1)
    if ramp_months <= 1:
        return np.ones(months)
    return np.clip(start_pct + (1 - start_pct) * (m - 1) / (ramp_months - 1), 0, 1)


def project(key: str, cfg: dict, base: dict, mult: dict | None = None) -> dict:
    """Return monthly arrays for one option. `base` holds Outlet 1 economics and menu-engineering results."""
    mult = {**NEUTRAL, **(mult or {})}
    o1, fin, opt = cfg["outlet1"], cfg["finance"], cfg["options"][key]
    T = fin["horizon_years"] * 12
    tax = fin["tax_rate"]
    ce = base["channel_econ"]
    food_pct = ce["dine_in"]["food_cost_pct"] * mult["food_cost"]
    food_pct_d = ce["delivery"]["food_cost_pct"] * mult["food_cost"]
    comm = o1["aggregator_commission"] * mult["commission"]
    deliv_var = comm + o1["packaging_pct_delivery"] + o1["delivery_discount_pct"]
    aov_di = ce["dine_in"]["aov"] * mult["aov"]
    aov_d = ce["delivery"]["aov"] * mult["aov"]

    capex = opt["capex"] * mult["capex"]
    deposit = opt.get("security_deposit", 0)
    pre_open = opt.get("pre_opening_cost", 0)

    if key in ("A_second_dine_in", "B_cloud_kitchen"):
        r = ramp_curve(T, opt["ramp_months"] * mult["ramp"], opt["ramp_start_pct"])
        covers = opt.get("steady_state_covers_per_day", 0) * mult["demand"] * r * DAYS_PER_MONTH
        orders = opt["steady_state_delivery_per_day"] * mult["demand"] * r * DAYS_PER_MONTH
        aov_d_opt = aov_d * (1 - opt.get("delivery_aov_discount", 0))
        rev_di, rev_d = covers * aov_di, orders * aov_d_opt
        revenue = rev_di + rev_d
        food = rev_di * food_pct + rev_d * food_pct_d
        variable = (food + rev_d * deliv_var
                    + revenue * (o1["utilities_pct_revenue"] + opt["marketing_pct_revenue"]))
        fixed = np.full(T, opt["rent_per_month"] + opt["staff_cost_per_month"] + opt["other_opex_per_month"])
        # Cannibalisation: Outlet 1 delivery orders lost, valued at Outlet 1's delivery contribution
        o1_orders = o1["delivery_orders_per_day"] * DAYS_PER_MONTH
        o1_contrib = aov_d * (1 - food_pct_d - deliv_var - o1["utilities_pct_revenue"] - o1["marketing_pct_revenue"])
        cannibal = opt["cannibalisation_outlet1_delivery"] * r * o1_orders * o1_contrib
        ebitda = revenue - variable - fixed - cannibal
    elif key == "C_optimise_outlet1":
        r = ramp_curve(T, opt["implementation_months"] + 1, 0.0)
        mi = base["menu_impact"]
        k = mult["menu_effect"]
        d_rev_di = mi["dine_in"]["delta_revenue"] * k / 12
        d_rev_d = mi["delivery"]["delta_revenue"] * k / 12
        d_fc = (mi["dine_in"]["delta_food_cost"] + mi["delivery"]["delta_food_cost"]) * k / 12 * mult["food_cost"]
        upsell = ce["dine_in"]["revenue"] / 12 * opt["upsell_training_aov_uplift"] * k * mult["aov"]
        revenue = (d_rev_di + d_rev_d + upsell) * r
        food = (d_fc + upsell * food_pct) * r
        variable = food + d_rev_d * r * deliv_var + revenue * (o1["utilities_pct_revenue"] + o1["marketing_pct_revenue"])
        fixed = np.zeros(T)
        cannibal = np.zeros(T)
        ebitda = revenue - variable
    else:
        raise KeyError(key)

    dep = np.full(T, capex / (fin["depreciation_years"] * 12))
    taxes = (ebitda - dep) * tax              # negative = tax saving against Outlet 1 profits
    op_cf = ebitda - taxes

    cf = np.zeros(T + 1)
    cf[0] = -(capex + deposit + pre_open * (1 - tax))
    cf[1:] = op_cf
    salvage = capex * fin["salvage_pct_capex"] * (1 - tax)   # fully depreciated, so salvage is taxable
    cf[-1] += deposit + salvage
    return {"revenue": revenue, "ebitda": ebitda, "cannibalisation": cannibal, "fixed": fixed,
            "cash_flow": cf, "initial_investment": -cf[0]}


def metrics(cf: np.ndarray, annual_rate: float, initial: float) -> dict:
    rm = monthly_rate(annual_rate)
    t = np.arange(len(cf))
    disc = cf / (1 + rm) ** t
    npv = disc.sum()
    cum, dcum = np.cumsum(cf), np.cumsum(disc)

    def first_positive(c):
        idx = np.where(c >= 0)[0]
        return int(idx[0]) if len(idx) else np.nan

    try:
        irr_m = brentq(lambda x: (cf / (1 + x) ** t).sum(), -0.5, 1.0)
        irr = (1 + irr_m) ** 12 - 1
    except ValueError:
        irr = np.nan
    return {"npv": npv, "irr": irr, "payback_months": first_positive(cum),
            "discounted_payback_months": first_positive(dcum),
            "profitability_index": 1 + npv / initial if initial else np.nan,
            "peak_cash_need": -cum.min(), "initial_investment": initial}


def evaluate_all(cfg: dict, base: dict, mult: dict | None = None) -> dict:
    r = discount_rate(cfg["finance"])
    out = {}
    for key in cfg["options"]:
        p = project(key, cfg, base, mult)
        out[key] = {**metrics(p["cash_flow"], r, p["initial_investment"]), "projection": p}
    return out
