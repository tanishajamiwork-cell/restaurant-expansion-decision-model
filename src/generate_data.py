"""Generates 12 months of SIMULATED item-level sales for Outlet 1.

Why simulated? Real restaurant POS data is confidential. Instead, the data is
built to match published Indian casual-dining benchmarks (food cost ~28-35% of
revenue, delivery ~35-40% of sales) so the analysis techniques are realistic,
while no real business's figures are disclosed.

What is simulated:
  * a 28-item Hyderabadi casual-dining menu with prices and recipe food costs
  * daily quantities per item, split into dine-in and delivery channels
  * weekly patterns (busier Fri-Sun), seasonality (festive Oct-Dec,
    softer monsoon months) and random day-to-day noise

Output: data/menu.csv and data/daily_item_sales.csv
"""
import numpy as np
import pandas as pd

from config import DATA, load

# item, category, dine-in price (INR), food cost % of price, popularity weight within category,
# delivery popularity multiplier (biryani travels well, breads and drinks less so)
MENU = [
    ("Chicken 65",              "Starters", 350, 0.30, 1.6, 1.0),
    ("Tandoori Chicken (Half)", "Starters", 380, 0.36, 1.4, 1.0),
    ("Paneer Tikka",            "Starters", 320, 0.34, 1.0, 0.9),
    ("Veg Manchurian",          "Starters", 260, 0.24, 0.9, 1.0),
    ("Apollo Fish",             "Starters", 420, 0.40, 0.4, 0.8),
    ("Mutton Seekh Kebab",      "Starters", 460, 0.44, 0.35, 0.8),
    ("Crispy Corn",             "Starters", 240, 0.20, 0.45, 0.9),

    ("Chicken Dum Biryani",     "Biryani",  380, 0.38, 3.0, 1.6),
    ("Mutton Biryani",          "Biryani",  480, 0.46, 1.6, 1.5),
    ("Veg Biryani",             "Biryani",  290, 0.26, 0.6, 1.3),
    ("Egg Biryani",             "Biryani",  280, 0.27, 0.6, 1.3),
    ("Prawn Biryani",           "Biryani",  520, 0.49, 0.3, 1.2),

    ("Butter Chicken",          "Curries",  390, 0.35, 1.8, 1.1),
    ("Paneer Butter Masala",    "Curries",  340, 0.31, 1.2, 1.1),
    ("Dal Makhani",             "Curries",  260, 0.18, 0.7, 1.0),
    ("Mutton Rogan Josh",       "Curries",  470, 0.45, 0.5, 1.0),
    ("Kadai Veg",               "Curries",  280, 0.24, 0.4, 0.9),

    ("Butter Naan",             "Breads",    70, 0.15, 2.6, 0.8),
    ("Tandoori Roti",           "Breads",    40, 0.12, 1.8, 0.7),
    ("Garlic Naan",             "Breads",    90, 0.16, 1.0, 0.8),
    ("Rumali Roti",             "Breads",    60, 0.14, 0.5, 0.5),

    ("Double ka Meetha",        "Desserts", 180, 0.22, 0.6, 0.7),
    ("Gulab Jamun",             "Desserts", 120, 0.20, 1.2, 0.9),
    ("Qubani ka Meetha",        "Desserts", 220, 0.30, 0.5, 0.6),
    ("Brownie with Ice Cream",  "Desserts", 240, 0.33, 0.3, 0.5),

    ("Fresh Lime Soda",         "Beverages", 110, 0.12, 1.2, 0.5),
    ("Irani Chai",              "Beverages",  60, 0.15, 1.0, 0.3),
    ("Mango Lassi",             "Beverages", 150, 0.25, 0.6, 0.6),
    ("Soft Drink",              "Beverages",  80, 0.45, 1.0, 0.7),
]

# Expected items of each category per dine-in cover / per delivery order
ITEMS_PER_UNIT = {
    "dine_in":  {"Starters": 0.38, "Biryani": 0.42, "Curries": 0.30, "Breads": 0.85, "Desserts": 0.18, "Beverages": 0.40},
    "delivery": {"Starters": 0.30, "Biryani": 0.78, "Curries": 0.26, "Breads": 0.45, "Desserts": 0.14, "Beverages": 0.12},
}
DELIVERY_MARKUP = 0.10  # menu prices on aggregator apps are ~10% higher to absorb commissions

# Month-of-year demand index (Jan..Dec): monsoon dip Jul-Aug, festive/Ramzan-style peaks late in year
SEASONALITY = [0.97, 0.95, 1.00, 1.02, 0.98, 0.95, 0.90, 0.92, 0.98, 1.06, 1.10, 1.15]


def build_menu() -> pd.DataFrame:
    menu = pd.DataFrame(MENU, columns=["item", "category", "price_dine_in", "food_cost_pct",
                                       "popularity_weight", "delivery_affinity"])
    menu.insert(0, "item_id", [f"M{i:02d}" for i in range(1, len(menu) + 1)])
    menu["price_delivery"] = (menu["price_dine_in"] * (1 + DELIVERY_MARKUP)).round(-1)
    menu["food_cost_per_unit"] = (menu["price_dine_in"] * menu["food_cost_pct"]).round(1)
    return menu


def simulate_sales(cfg: dict, menu: pd.DataFrame, year: int = 2025) -> pd.DataFrame:
    rng = np.random.default_rng(cfg["seed"])
    o1 = cfg["outlet1"]
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")

    # Average day-of-week factor normalised so the yearly mean equals the base volume
    dow = np.where(dates.dayofweek >= 4, 1 + o1["weekend_uplift"], 1.0)
    dow = dow / dow.mean()
    season = np.array([SEASONALITY[m - 1] for m in dates.month])
    season = season / season.mean()

    rows = []
    for channel, base_units in (("dine_in", o1["dine_in_covers_per_day"]),
                                ("delivery", o1["delivery_orders_per_day"])):
        # daily covers / orders with ~8% random noise
        units = base_units * dow * season * rng.lognormal(0, 0.08, len(dates))
        for cat, per_unit in ITEMS_PER_UNIT[channel].items():
            items = menu[menu["category"] == cat]
            w = items["popularity_weight"].to_numpy()
            if channel == "delivery":
                w = w * items["delivery_affinity"].to_numpy()
            share = w / w.sum()
            for (_, it), s in zip(items.iterrows(), share):
                lam = units * per_unit * s
                qty = rng.poisson(lam)
                price = it["price_delivery"] if channel == "delivery" else it["price_dine_in"]
                rows.append(pd.DataFrame({
                    "date": dates, "channel": channel, "item_id": it["item_id"],
                    "qty": qty, "unit_price": price,
                    "unit_food_cost": it["food_cost_per_unit"],
                    "covers_or_orders": np.round(units).astype(int),
                }))
    sales = pd.concat(rows, ignore_index=True)
    sales["revenue"] = sales["qty"] * sales["unit_price"]
    sales["food_cost"] = sales["qty"] * sales["unit_food_cost"]
    return sales


def main(cfg: dict | None = None):
    cfg = cfg or load()
    DATA.mkdir(exist_ok=True)
    menu = build_menu()
    sales = simulate_sales(cfg, menu)
    menu.to_csv(DATA / "menu.csv", index=False)
    sales.to_csv(DATA / "daily_item_sales.csv", index=False)
    return menu, sales


if __name__ == "__main__":
    m, s = main()
    print(f"{len(m)} menu items, {len(s):,} sales rows, revenue INR {s['revenue'].sum()/1e7:.2f} Cr")
