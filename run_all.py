"""Runs the full analysis end to end: data -> menu engineering -> unit economics ->
option valuation -> risk -> scorecard -> charts. Usage: python run_all.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import pandas as pd  # noqa: E402

import charts  # noqa: E402
import config  # noqa: E402
import generate_data  # noqa: E402
import menu_engineering  # noqa: E402
import options_model  # noqa: E402
import risk  # noqa: E402
import scorecard  # noqa: E402
import unit_economics  # noqa: E402


def main():
    cfg = config.load()
    menu, sales = generate_data.main(cfg)
    classified, menu_impact = menu_engineering.main(menu, sales, cfg)
    ce, pnl, be = unit_economics.main(sales, cfg)
    base = {"channel_econ": ce, "menu_impact": menu_impact}

    results = options_model.evaluate_all(cfg, base)
    labels = {k: v["label"] for k, v in cfg["options"].items()}
    summary = pd.DataFrame({labels[k]: {m: v for m, v in r.items() if m != "projection"} for k, r in results.items()}).T
    summary.to_csv(config.TABLES / "base_case_option_metrics.csv")

    sims, mc_summary, tor, wtbt = risk.main(cfg, base)
    sc = scorecard.build(cfg, results, mc_summary)

    charts.menu_matrix(classified)
    charts.monthly_revenue(sales)
    charts.pnl_waterfall(pnl)
    charts.where_100_goes(ce, cfg["outlet1"])
    charts.cumulative_cash(results, labels)
    charts.npv_distributions(sims, mc_summary, labels)
    charts.tornado_chart(tor, labels)
    charts.scorecard_chart(sc, cfg)

    # ---- console summary ----
    L = 1e5
    print(f"Discount rate (CAPM + size premium): {config.discount_rate(cfg['finance']):.1%}")
    print(f"Outlet 1: revenue ₹{pnl['Total revenue']/L:,.0f}L, EBITDA ₹{pnl['EBITDA']/L:,.0f}L "
          f"({pnl['EBITDA margin %']:.1f}%), break-even {be['break_even_dine_in_covers_per_day']:.0f} covers/day, "
          f"margin of safety {be['margin_of_safety_pct']:.0f}%")
    print("\nBase case:")
    for k, r in results.items():
        print(f"  {labels[k]:<45} NPV ₹{r['npv']/L:7.1f}L  IRR {r['irr']:6.1%}  payback {r['payback_months']} months")
    print("\nMonte Carlo:")
    for k in results:
        s = mc_summary.loc[k]
        print(f"  {labels[k]:<45} mean ₹{s['mean_npv']/L:7.1f}L  P5 ₹{s['p5_npv']/L:7.1f}L  "
              f"P95 ₹{s['p95_npv']/L:7.1f}L  P(NPV<0) {s['prob_npv_negative']:.0%}")
    print("\nWhat has to be true (NPV = 0):")
    print(wtbt.round(1).to_string(index=False))
    print("\nScorecard:")
    print(sc["weighted_total"].round(2).to_string())


if __name__ == "__main__":
    main()
