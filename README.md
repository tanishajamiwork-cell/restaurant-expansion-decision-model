# Restaurant expansion decision model

A restaurant in Hyderabad is doing well and the owners want to grow. They have three options:

- A. open a second dine-in outlet (about ₹1.46 crore upfront)
- B. open a delivery-only cloud kitchen (about ₹41 lakh)
- C. improve the current outlet first by reworking the menu and training staff to upsell (about ₹8 lakh)

I wanted to see which one actually makes sense once you look at the numbers properly, so I built this model in Python.

The restaurant data is simulated. I didn't want to use any real business's sales, so I generated a year of item-level sales for a 29-dish menu and set the costs to match typical Indian restaurant figures (food cost around 32% of revenue, rent around 9%, aggregator commission 25%).

## What I did

1. Menu engineering (Kasavana-Smith matrix): sorted each dish by popularity and margin within its category, then estimated what happens if you reprice, promote or drop dishes.
2. Unit economics: P&L for the outlet, contribution per dine-in guest vs per delivery order, and break-even covers per day.
3. Valued the three options on monthly incremental cash flows over a 5-year lease (NPV, IRR, payback), including cannibalisation of the current outlet's delivery orders. Discount rate 18.4% from CAPM plus a small-business premium.
4. Monte Carlo (10,000 runs) and a tornado chart to see how sensitive each option is to demand, costs, capex overruns and so on.

## Results

| Option | Investment | NPV | IRR | Payback | Chance NPV < 0 |
|---|---:|---:|---:|---:|---:|
| A. Second outlet | ₹145.7 L | ₹-0.1 L | 18.4% | 45 months | 83% |
| B. Cloud kitchen | ₹40.6 L | ₹-6.1 L | 12.0% | 51 months | 91% |
| C. Fix current outlet | ₹7.6 L | ₹9.4 L | 80.2% | 19 months | 1% |

The main thing I found is that a delivery rupee is worth much less than a dine-in rupee. After food, commission, discounts and packaging, delivery leaves about ₹27 of every ₹100 to pay rent and salaries, compared with ₹62 for dine-in. That's why the cloud kitchen doesn't work at 25% commission even though it's cheap to set up.

The second outlet only breaks even if it gets 160 covers a day, which is exactly what I assumed, so there's no room for error. My recommendation is to do C now and treat A as a later decision once there's better evidence about the new location. The reasoning is in [memo.md](memo.md).

![Where each ₹100 goes](outputs/charts/04_where_each_100_goes.png)

![NPV distributions](outputs/charts/06_npv_distributions.png)

## Running it

```
pip install -r requirements.txt
python run_all.py
```

All the inputs are in `assumptions.yaml`, so you can change something (for example the commission rate) and re-run. Charts go to `outputs/charts` and result tables to `outputs/tables`.

## Limitations

- Simulated data, so the specific numbers are illustrative. The method would work the same on real POS data.
- Inputs in the Monte Carlo are drawn independently. In reality low demand and low order values probably go together.
- No inflation, working capital or debt.
- The menu matrix uses rupee margin, which favours expensive dishes.
