# Memo: which growth option should the restaurant pick?

This is written as if for the owners of the restaurant. The restaurant and its numbers are simulated (see the README), so the figures are illustrative.

## Recommendation

Do option C (fix the current outlet) now. Don't do the cloud kitchen at current commission rates. Come back to the second outlet in 6 to 9 months, once there's better evidence about the location.

## Where the restaurant is today

Revenue is about ₹5.5 crore a year with a 15.5% EBITDA margin. Break-even is about 118 dine-in covers a day and the outlet does about 175, so there's a reasonable cushion.

The most useful thing I found is how different the two channels are. From every ₹100 of revenue:

| | Dine-in | Delivery |
|---|---:|---:|
| Food | 32 | 32 |
| Aggregator commission | 0 | 25 |
| Discounts and packaging | 0 | 10 |
| Utilities and marketing | 6 | 6 |
| Left over for rent, staff and profit | 62 | 27 |

So a delivery order contributes less than half of what a dine-in guest does.

## The three options

| | A. Second outlet | B. Cloud kitchen | C. Fix current outlet |
|---|---:|---:|---:|
| Upfront cost | ₹145.7 L | ₹40.6 L | ₹7.6 L |
| NPV at 18.4% | ₹-0.1 L | ₹-6.1 L | ₹9.4 L |
| IRR | 18.4% | 12.0% | 80.2% |
| Payback | 45 months | 51 months | 19 months |
| Average NPV in simulation | ₹-51.6 L | ₹-26.2 L | ₹6.3 L |
| Chance of NPV below zero | 83% | 91% | 1% |

Option A brings in the most cash over five years (about ₹98 lakh), but most of it comes late, so it only just covers the 18.4% hurdle rate. It also needs 160 covers a day to break even, which is exactly what I assumed. If the new location does even slightly worse, it loses money.

Option B is cheap to set up, but with 25% commission and about 8% spent on in-app ads there isn't enough margin left. It would need commission below about 24% and more than 156 orders a day. At 20% commission the NPV goes up to about ₹30 lakh, so a better deal with the aggregators would change the answer.

Option C is small, but it's low risk. It still breaks even if only 40% of the expected improvement actually happens.

The simulation results are worse than the base case because I made the ranges lopsided on purpose. Demand can fall by up to 30% but only rise by 15%, and capex can overrun by up to 30%. New-site plans usually turn out too optimistic.

## When the second outlet would make sense

I'd go ahead with A only if:

- there's evidence the new site can do around 185+ covers a day (about 15% above break-even)
- the fit-out comes in under about ₹1 crore (every ₹10 lakh saved adds roughly ₹8 lakh of NPV)
- the lease includes a rent-free period for the fit-out
- at least 60% of the menu improvements from option C have actually shown up
- there's someone ready to run the new outlet

## Risks with option C

- Guests may push back on price increases for popular dishes. I'd raise prices in two steps, and I wouldn't apply the full 7% to the chicken biryani, since it's half of all biryani orders.
- The matrix flags some dishes as "dogs" that may still matter to regulars (for example Double ka Meetha). I'd keep those regardless.
