"""All charts for the README and strategy memo (static PNGs, light background).

Colour is used for identity only, in a fixed order: Option A = blue,
Option B = orange, Option C = aqua, everywhere.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import CHARTS

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, TEXT2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
OPT_COLOR = {"A_second_dine_in": SERIES[0], "B_cloud_kitchen": SERIES[1], "C_optimise_outlet1": SERIES[2]}
SIM_NOTE = "Simulated data, calibrated to Indian casual-dining benchmarks"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titleweight": "bold", "axes.titlesize": 11,
    "figure.dpi": 150, "savefig.bbox": "tight", "axes.axisbelow": True,
})


def lakh(x, _=None):
    return f"₹{x/1e5:,.0f}L"


def _save(fig, name, note=SIM_NOTE):
    if note:
        fig.text(0.99, 1.0, note, fontsize=8, color=TEXT2, ha="right", va="bottom", style="italic")
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / name, facecolor="white")
    plt.close(fig)


LABEL_OFFSETS = {"Chicken 65": (6, -22), "Kadai Veg": (-48, 6), "Soft Drink": (6, -20)}


def menu_matrix(cl: pd.DataFrame):
    cats = list(dict.fromkeys(cl["category"]))
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    for ax, cat in zip(axes.flat, cats):
        g = cl[cl.category == cat]
        x, y = g["mix_share"] * 100, g["cm_per_unit"]
        px, py = g["popularity_threshold"].iloc[0] * 100, g["cm_threshold"].iloc[0]
        ax.scatter(x, y, s=60, color=SERIES[0], edgecolor="white", linewidth=1.5, zorder=3)
        for _, r in g.iterrows():
            ax.annotate(f"{r['item']}\n({r['quadrant']})", (r["mix_share"] * 100, r["cm_per_unit"]),
                        xytext=LABEL_OFFSETS.get(r["item"], (6, 4)), textcoords="offset points", fontsize=7.5, color=TEXT)
        ax.axvline(px, color=TEXT2, lw=1, ls="--")
        ax.axhline(py, color=TEXT2, lw=1, ls="--")
        ax.set_title(cat, loc="left")
        ax.set_xlabel("Menu-mix share in category (%)")
        ax.set_ylabel("Contribution margin per item (₹)")
        xmax = max(x.max() * 1.35, px * 2)
        ax.set_xlim(0, xmax)
        ymin, ymax = y.min(), y.max()
        pad = (ymax - ymin) * 0.25 + 1
        ax.set_ylim(ymin - pad, ymax + pad)
        for (tx, ty, lab) in ((0.98, 0.97, "STARS"), (0.98, 0.03, "PLOWHORSES"), (0.02, 0.97, "PUZZLES"), (0.02, 0.03, "DOGS")):
            ax.text(tx, ty, lab, transform=ax.transAxes, ha="right" if tx > 0.5 else "left",
                    va="top" if ty > 0.5 else "bottom", fontsize=8, color=TEXT2, fontweight="bold")
    fig.suptitle("Menu-engineering matrix (Kasavana-Smith), by category", x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    _save(fig, "01_menu_engineering_matrix.png")


def monthly_revenue(sales: pd.DataFrame):
    s = sales.copy()
    s["month"] = pd.to_datetime(s["date"]).dt.to_period("M").dt.to_timestamp()
    m = s.groupby(["month", "channel"])["revenue"].sum().unstack()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for ch, col, lab in (("dine_in", SERIES[0], "Dine-in"), ("delivery", SERIES[1], "Delivery")):
        ax.plot(m.index, m[ch], color=col, lw=2, marker="o", ms=4)
        ax.annotate(lab, (m.index[-1], m[ch].iloc[-1]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEXT, fontweight="bold")
    ax.yaxis.set_major_formatter(lakh)
    ax.set_ylim(0, None)
    ax.set_title("Outlet 1 monthly revenue by channel", loc="left")
    _save(fig, "02_monthly_revenue_by_channel.png")


def pnl_waterfall(pnl: pd.Series):
    items = ["Total revenue", "Food cost", "Aggregator commission", "Delivery discounts", "Packaging",
             "Staff", "Rent", "Utilities", "Marketing", "Other overheads"]
    vals = [pnl[i] for i in items]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    running = 0
    for i, (lab, v) in enumerate(zip(items, vals)):
        bottom = running if v < 0 else 0
        h = v if v > 0 else -v
        bottom = running + v if v < 0 else 0
        ax.bar(i, h, bottom=bottom, color=SERIES[0] if v > 0 else "#b8b8b8", width=0.65, edgecolor="white", lw=2)
        ax.text(i, bottom + h + running * 0.01 + 1e5, f"{v/1e5:,.0f}", ha="center", fontsize=8, color=TEXT)
        running += v
    ax.bar(len(items), running, color=SERIES[2], width=0.65, edgecolor="white", lw=2)
    ax.text(len(items), running + 1e5, f"{running/1e5:,.0f}\n({running/pnl['Total revenue']*100:.1f}%)",
            ha="center", fontsize=8, fontweight="bold")
    ax.set_xticks(range(len(items) + 1), [*items, "EBITDA"], rotation=30, ha="right")
    ax.yaxis.set_major_formatter(lakh)
    ax.set_title("Outlet 1 annual P&L: from revenue to EBITDA (₹ lakh)", loc="left")
    _save(fig, "03_outlet1_pnl_waterfall.png")


def where_100_goes(ce: dict, o1: dict):
    rows = {}
    for ch in ("dine_in", "delivery"):
        e = ce[ch]
        d = {"Food": e["food_cost_pct"]}
        if ch == "delivery":
            d.update({"Commission": o1["aggregator_commission"], "Discounts + packaging":
                      o1["delivery_discount_pct"] + o1["packaging_pct_delivery"]})
        else:
            d.update({"Commission": 0, "Discounts + packaging": 0})
        d["Utilities + marketing"] = o1["utilities_pct_revenue"] + o1["marketing_pct_revenue"]
        d["Contribution left for fixed costs"] = e["contribution_margin_pct"]
        rows["Dine-in" if ch == "dine_in" else "Delivery"] = d
    df = pd.DataFrame(rows).T * 100
    fig, ax = plt.subplots(figsize=(10, 3.2))
    left = np.zeros(len(df))
    cols = ["#b8b8b8", SERIES[1], SERIES[3], "#8c8c8c", SERIES[2]]
    for c, col in zip(df.columns, cols):
        ax.barh(df.index, df[c], left=left, color=col, edgecolor="white", lw=2, height=0.55, label=c)
        for i, v in enumerate(df[c]):
            if v >= 4:
                ax.text(left[i] + v / 2, i, f"₹{v:.0f}", ha="center", va="center", fontsize=9,
                        color="white" if col not in ("#b8b8b8",) else TEXT, fontweight="bold")
        left += df[c].to_numpy()
    ax.set_xlim(0, 100)
    ax.invert_yaxis()
    ax.grid(False)
    ax.legend(ncol=5, loc="upper left", bbox_to_anchor=(0, -0.18), frameon=False, fontsize=8.5)
    ax.set_title("Where each ₹100 of revenue goes, by channel", loc="left")
    _save(fig, "04_where_each_100_goes.png")


def cumulative_cash(results: dict, labels: dict):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ends = {}
    for k, r in results.items():
        cum = np.cumsum(r["projection"]["cash_flow"])
        ax.plot(range(len(cum)), cum, color=OPT_COLOR[k], lw=2)
        ends[k] = cum[-1]
    # spread end labels so they never overlap
    order = sorted(ends, key=ends.get)
    span = max(ends.values()) - min(ends.values()) + 1
    min_gap = 12e5 if span < 1e7 else span * 0.06
    placed = []
    for k in order:
        y = ends[k] if not placed else max(ends[k], placed[-1] + min_gap)
        placed.append(y)
        ax.annotate(labels[k].split(" (")[0], (60, ends[k]), xytext=(66, y), textcoords="data",
                    va="center", color=TEXT, fontsize=9, fontweight="bold", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=OPT_COLOR[k], lw=1.5, shrinkA=0, shrinkB=2))
    ax.set_xlim(-2, 62)
    ax.text(60, max(ends.values()), "deposit +\nsalvage  ", ha="right", va="bottom", fontsize=7.5, color=TEXT2)
    ax.axhline(0, color=TEXT2, lw=1)
    ax.yaxis.set_major_formatter(lakh)
    ax.set_xlabel("Months after decision")
    ax.set_title("Cumulative cash flow, base case (payback = where a line crosses zero)", loc="left", pad=14)
    _save(fig, "05_cumulative_cash_flow.png")


def npv_distributions(sims: pd.DataFrame, summ: pd.DataFrame, labels: dict):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), sharey=False)
    for ax, k in zip(axes, labels):
        npv = sims.loc[sims.option == k, "npv"] / 1e5
        ax.hist(npv, bins=60, color=OPT_COLOR[k], edgecolor="white", linewidth=0.6)
        ax.axvline(0, color=TEXT, lw=1.2)
        s = summ.loc[k]
        for q, lab in (("p5_npv", "P5"), ("p50_npv", "P50"), ("p95_npv", "P95")):
            ax.axvline(s[q] / 1e5, color=TEXT2, lw=1, ls="--")
            ax.text(s[q] / 1e5, ax.get_ylim()[1] * 0.97, f" {lab}", fontsize=8, color=TEXT2, va="top")
        ax.set_title(labels[k], loc="left", fontsize=10)
        ax.text(0.02, 0.80, f"Mean NPV ₹{s['mean_npv']/1e5:,.1f}L\nP(NPV < 0) = {s['prob_npv_negative']:.0%}",
                transform=ax.transAxes, fontsize=9, va="top",
                bbox=dict(boxstyle="round", fc="white", ec=GRID))
        ax.set_xlabel("NPV (₹ lakh)")
    axes[0].set_ylabel("Simulations")
    fig.suptitle("Monte Carlo: distribution of NPV across 10,000 scenarios", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _save(fig, "06_npv_distributions.png")


def tornado_chart(tor: pd.DataFrame, labels: dict):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.4))
    for ax, k in zip(axes, labels):
        t = tor[(tor.option == k) & (tor.swing > 1)].sort_values("swing").tail(6)
        base = t["base_npv"].iloc[0] / 1e5
        y = np.arange(len(t))
        lo, hi = t["npv_at_low"] / 1e5, t["npv_at_high"] / 1e5
        left = np.minimum(lo, hi)
        ax.barh(y, (np.maximum(lo, hi) - left), left=left, color=OPT_COLOR[k], height=0.55, edgecolor="white", lw=2)
        ax.axvline(base, color=TEXT, lw=1.2)
        ax.set_yticks(y, t["input"])
        ax.set_xlabel("NPV (₹ lakh) when input is at its low / high value")
        ax.set_title(labels[k], loc="left", fontsize=10)
        ax.text(base, -0.75, f" base case {base:,.1f}", fontsize=8, color=TEXT2, va="center")
        ax.set_ylim(-1, len(t) - 0.4)
    fig.suptitle("Tornado: which assumptions move NPV the most", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _save(fig, "07_tornado_sensitivity.png")


def scorecard_chart(sc: pd.DataFrame, cfg: dict):
    keys = list(cfg["options"])
    fig, ax = plt.subplots(figsize=(9, 3))
    y = np.arange(len(sc))
    ax.barh(y, sc["weighted_total"], color=[OPT_COLOR[k] for k in keys], height=0.55, edgecolor="white", lw=2)
    for i, v in enumerate(sc["weighted_total"]):
        ax.text(v + 0.05, i, f"{v:.2f}", va="center", fontweight="bold")
    ax.set_yticks(y, sc.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 5.5)
    ax.set_xlabel("Weighted score (1 = worst, 5 = best)")
    ax.set_title("Decision scorecard: financial and strategic criteria combined", loc="left")
    _save(fig, "08_decision_scorecard.png")
