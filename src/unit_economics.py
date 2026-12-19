"""Outlet 1 unit economics: annual P&L, per-cover / per-order economics and break-even.

Key ideas
---------
* Contribution margin per cover/order = what each guest or order leaves after the
  costs that move with volume (food, aggregator commission, packaging, discounts,
  utilities and marketing taken as % of revenue).
* Fixed costs (rent, staff, other overheads) must be covered by those contributions.
* Break-even volume = fixed costs / contribution per unit. Comparing it with actual
  volume gives the "margin of safety": how far sales can fall before the outlet loses money.
"""
import pandas as pd

from config import TABLES, DAYS_PER_MONTH


def channel_economics(sales: pd.DataFrame, o1: dict) -> dict:
    """Per-unit economics for each channel, measured from the simulated sales data."""
    out = {}
    for ch, g in sales.groupby("channel"):
        units = g.drop_duplicates("date")["covers_or_orders"].sum()
        revenue = g["revenue"].sum()
        food = g["food_cost"].sum()
        aov = revenue / units
        food_pct = food / revenue
        var_pct = food_pct + o1["utilities_pct_revenue"] + o1["marketing_pct_revenue"]
        if ch == "delivery":
            var_pct += o1["aggregator_commission"] + o1["packaging_pct_delivery"] + o1["delivery_discount_pct"]
        out[ch] = {"units_per_year": units, "revenue": revenue, "aov": aov, "food_cost_pct": food_pct,
                   "variable_cost_pct": var_pct, "contribution_per_unit": aov * (1 - var_pct),
                   "contribution_margin_pct": 1 - var_pct}
    return out


def annual_pnl(sales: pd.DataFrame, o1: dict) -> pd.Series:
    d = sales[sales.channel == "delivery"]["revenue"].sum()
    dine = sales[sales.channel == "dine_in"]["revenue"].sum()
    rev = d + dine
    lines = {
        "Revenue - dine-in": dine,
        "Revenue - delivery": d,
        "Total revenue": rev,
        "Food cost": -sales["food_cost"].sum(),
        "Aggregator commission": -d * o1["aggregator_commission"],
        "Delivery discounts": -d * o1["delivery_discount_pct"],
        "Packaging": -d * o1["packaging_pct_delivery"],
        "Staff": -o1["staff_cost_per_month"] * 12,
        "Rent": -o1["rent_per_month"] * 12,
        "Utilities": -rev * o1["utilities_pct_revenue"],
        "Marketing": -rev * o1["marketing_pct_revenue"],
        "Other overheads": -o1["other_opex_per_month"] * 12,
    }
    s = pd.Series(lines)
    s["EBITDA"] = s.drop(["Revenue - dine-in", "Revenue - delivery"]).sum()
    s["EBITDA margin %"] = s["EBITDA"] / rev * 100
    return s


def break_even(ch_econ: dict, o1: dict) -> dict:
    fixed_month = o1["rent_per_month"] + o1["staff_cost_per_month"] + o1["other_opex_per_month"]
    d, di = ch_econ["delivery"], ch_econ["dine_in"]
    # Hold the current channel mix constant: one "blended unit" = 1 dine-in cover + k delivery orders
    k = d["units_per_year"] / di["units_per_year"]
    blended_contribution = di["contribution_per_unit"] + k * d["contribution_per_unit"]
    be_covers_day = fixed_month / blended_contribution / DAYS_PER_MONTH
    actual_covers_day = di["units_per_year"] / 365
    return {"fixed_cost_per_month": fixed_month,
            "break_even_dine_in_covers_per_day": be_covers_day,
            "break_even_delivery_orders_per_day": be_covers_day * k,
            "actual_dine_in_covers_per_day": actual_covers_day,
            "actual_delivery_orders_per_day": actual_covers_day * k,
            "margin_of_safety_pct": (1 - be_covers_day / actual_covers_day) * 100}


def main(sales, cfg):
    o1 = cfg["outlet1"]
    ce = channel_economics(sales, o1)
    pnl = annual_pnl(sales, o1)
    be = break_even(ce, o1)
    TABLES.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(ce).round(3).to_csv(TABLES / "channel_unit_economics.csv")
    pnl.round(0).to_csv(TABLES / "outlet1_annual_pnl.csv", header=["INR"])
    pd.Series(be).round(1).to_csv(TABLES / "outlet1_break_even.csv", header=["value"])
    return ce, pnl, be
