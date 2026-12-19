"""Menu engineering (Kasavana & Smith, 1982) and the impact of acting on it.

The idea: every menu item is judged on two things.
  1. Popularity: its share of units sold within its category (its "menu mix").
  2. Profitability: its contribution margin (CM) = price - food cost per unit.

Thresholds (the standard Kasavana-Smith rules):
  * Popular if menu-mix share >= 70% of an equal share (0.7 / number of items in the category).
    The 70% rule avoids labelling items "unpopular" just for being slightly below average.
  * Profitable if CM >= the category's volume-weighted average CM.

That gives four quadrants, each with a management action:
  Star       popular, high CM   -> keep, protect quality, feature prominently
  Plowhorse  popular, low CM    -> raise price carefully or cut portion/recipe cost
  Puzzle     unpopular, high CM -> reposition: better menu placement, staff recommendation
  Dog        unpopular, low CM  -> remove or rework

Items are compared WITHIN their category: comparing a naan's margin with a
biryani's would label every bread a "dog", which is meaningless.
"""
import numpy as np
import pandas as pd

from config import TABLES


def classify(menu: pd.DataFrame, sales: pd.DataFrame) -> pd.DataFrame:
    """Return one row per item with its menu-mix share, CM and quadrant (dine-in + delivery combined)."""
    agg = (sales.groupby("item_id")
                .agg(units=("qty", "sum"), revenue=("revenue", "sum"), food_cost=("food_cost", "sum"))
                .reset_index())
    df = menu.merge(agg, on="item_id")
    df["cm_per_unit"] = (df["revenue"] - df["food_cost"]) / df["units"]
    df["total_cm"] = df["revenue"] - df["food_cost"]

    out = []
    for cat, g in df.groupby("category", sort=False):
        g = g.copy()
        n = len(g)
        g["mix_share"] = g["units"] / g["units"].sum()
        g["popularity_threshold"] = 0.7 / n
        g["cm_threshold"] = g["total_cm"].sum() / g["units"].sum()  # weighted average CM
        g["popular"] = g["mix_share"] >= g["popularity_threshold"]
        g["profitable"] = g["cm_per_unit"] >= g["cm_threshold"]
        out.append(g)
    df = pd.concat(out)
    df["quadrant"] = np.select(
        [df.popular & df.profitable, df.popular & ~df.profitable, ~df.popular & df.profitable],
        ["Star", "Plowhorse", "Puzzle"], default="Dog")
    return df


def action_impact(classified: pd.DataFrame, sales: pd.DataFrame, actions: dict) -> dict:
    """Estimate the annual change in revenue and food cost if management acts on the matrix.

    Rules applied (parameters in assumptions.yaml -> menu_actions):
      Plowhorses: price +p%. Volume changes by elasticity * p% (e.g. -0.9 * 7% = -6.3%).
      Puzzles:    volume +u% from better placement and staff recommendations.
      Dogs:       removed. A share of their demand moves to the category's Stars
                  (guests still order something); the rest is lost.
    Calculated separately for dine-in and delivery so channel costs can be applied later.
    """
    p = actions["plowhorse_price_increase"]
    e = actions["price_elasticity"]
    u = actions["puzzle_promotion_volume_uplift"]
    r = actions["dog_removal_recapture"]

    by_ch = (sales.groupby(["channel", "item_id"])
                  .agg(units=("qty", "sum"), price=("unit_price", "mean"), unit_fc=("unit_food_cost", "mean"))
                  .reset_index()
                  .merge(classified[["item_id", "item", "category", "quadrant"]], on="item_id"))

    results = {}
    for ch, g in by_ch.groupby("channel"):
        g = g.copy()
        g["new_units"] = g["units"].astype(float)
        g["new_price"] = g["price"]

        ph = g.quadrant == "Plowhorse"
        g.loc[ph, "new_price"] = g.loc[ph, "price"] * (1 + p)
        g.loc[ph, "new_units"] = g.loc[ph, "units"] * (1 + e * p)

        pz = g.quadrant == "Puzzle"
        g.loc[pz, "new_units"] = g.loc[pz, "units"] * (1 + u)

        dog = g.quadrant == "Dog"
        for cat, cg in g[dog].groupby("category"):
            moved = cg["units"].sum() * r
            stars = (g.category == cat) & (g.quadrant == "Star")
            if not stars.any():  # no star in category: move demand to the best-selling item
                stars = g.index == g[g.category == cat]["units"].idxmax()
            w = g.loc[stars, "units"] / g.loc[stars, "units"].sum()
            g.loc[stars, "new_units"] += moved * w
        g.loc[dog, "new_units"] = 0

        rev0 = (g.units * g.price).sum()
        rev1 = (g.new_units * g.new_price).sum()
        fc0 = (g.units * g.unit_fc).sum()
        fc1 = (g.new_units * g.unit_fc).sum()
        results[ch] = {"revenue_before": rev0, "revenue_after": rev1,
                       "food_cost_before": fc0, "food_cost_after": fc1,
                       "delta_revenue": rev1 - rev0, "delta_food_cost": fc1 - fc0,
                       "delta_gross_profit": (rev1 - fc1) - (rev0 - fc0)}
    return results


def main(menu, sales, cfg):
    TABLES.mkdir(parents=True, exist_ok=True)
    cl = classify(menu, sales)
    cols = ["item", "category", "price_dine_in", "food_cost_pct", "units", "mix_share",
            "cm_per_unit", "cm_threshold", "quadrant", "total_cm"]
    cl[cols].round(3).to_csv(TABLES / "menu_engineering_matrix.csv", index=False)
    impact = action_impact(cl, sales, cfg["menu_actions"])
    pd.DataFrame(impact).T.round(0).to_csv(TABLES / "menu_action_impact.csv")
    return cl, impact
