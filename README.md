# Testing Put-Call Parity on Live Apple Options

> **Result:** no riskless arbitrage found in live Apple options after trading costs. Apparent profits came from delayed data and from the early-exercise value of American puts.

Does put-call parity hold in real markets, or can you find free money? This project tests the no-arbitrage relationship between calls and puts on live Apple (AAPL) options in Python, explains where apparent arbitrage comes from, and measures the value of early exercise in American-style options.

## Related project

[Monte Carlo and Black-Scholes option pricing](https://github.com/tuau1/monte_carlo_option_pricing): pricing a real Apple option by simulation and comparing it with Black-Scholes and the market price.

## Key findings

1. **No riskless arbitrage after trading costs.** Every conversion, and every reversal near the money, lost money after costs once the timing shift was removed. The only apparent profits were high-strike reversals, where early exercise can break the hedge.
2. **Apparent arbitrage came from delayed data.** In one run, strikes near the money implied a stock price about **$1.46 below** the price fed into the formula. A shift that's about the same at every strike near and below the money points to one shared input, not mispriced options: the free option quotes and the stock price were from different moments. (At the highest strikes the gap is wider, which is the early-exercise effect in finding 4.)
3. **Near the money, parity holds within about 30 cents.** Measured against the stock price the options themselves imply (the baseline), strikes near the money stayed mostly within **±$0.30**, about the size of normal bid-ask noise.
4. **Early exercise has a measurable price.** At high strikes, deep in-the-money American puts are worth more than the European formula assumes. The gap reached about **−$1.78** for the December 2026 expiration and **−$2.69** for January 2027 at the $400 strike, growing with time to expiration, as theory predicts. Part of that gap is quote noise ([see below](#why-the-high-strike-reversals-arent-free-money)).

![Early-exercise effect](charts/01_early_exercise_effect.png)

![Timing artifact](charts/02_timing_artifact.png)

![No arbitrage after costs](charts/03_no_arbitrage_after_costs.png)

## The idea

A call plus cash that grows to the strike by expiration pays exactly the same at expiration as a put plus one share of stock. Two things with identical payoffs must cost the same today, so:

**C − P = S − K·e⁻ʳᵀ**

where C and P are the call and put prices, S is the stock price, K is the strike, r is the risk-free rate, and T is the time to expiration in years. Unlike Black-Scholes, this needs no estimate of volatility.

If the market breaks the equation, two trades lock in the difference:

- **Conversion** (call too expensive): sell the call, buy the put, buy the stock
- **Reversal** (call too cheap): buy the call, sell the put, short the stock

## Method

1. **Data:** AAPL option chains and minute-level stock prices from Yahoo Finance via `yfinance`, for the December 18, 2026 and January 15, 2027 expirations
2. **Matching:** each call is paired with the put at the same strike
3. **Filtering:** only options with real quotes (bids above zero) and strikes within 15% of the stock price
4. **Parity gap at mid prices:** (C − P) minus (S − K·e⁻ʳᵀ), with r = 3.97% (3-month Treasury yield, FRED series DTB3)
5. **Executable test:** the profit of each conversion and reversal when buying at the ask and selling at the bid
6. **Timing check:** the stock price each strike's options imply, S_implied = C − P + K·e⁻ʳᵀ, compared across strikes; a uniform shift points to a timing mismatch
7. **Relative test:** each strike's implied price compared with the near-the-money baseline (the median for strikes within 3% of the stock price) instead of the stock price itself, which removes the timing problem (both expirations were captured in the same run); the executable test is then repeated with this baseline (the stock price the options themselves imply) in place of the stock price itself
8. **Dividends:** Apple's last ex-dividend date (mid-November 2026) fell before the data was pulled on November 19, and the next is expected after both expirations, so no dividend falls between the data pull and either expiration, and no adjustment was needed

## Why the high-strike reversals aren't free money

After removing the timing shift, reversals at the highest strikes still show a profit (up to about $0.47 per share for December and $1.53 for January). They aren't riskless: a reversal there sells a deep in-the-money **American** put, which the buyer can exercise early, breaking the hedge. If that happens, you pay the strike early and lose up to the interest on it (K·(1 − e⁻ʳᵀ): about $1.26 and $2.47 at the $400 strike, with r = 3.97%), more than the profit at every strike. Shorting the stock also has a borrowing cost the formula ignores.

The negative gap at those strikes reflects the market pricing that early-exercise right (with some quote noise on top), not a mistake. The interest on the strike is also the most that early exercise alone can explain, and the gaps at the $400 strike (about −$1.78 and −$2.69) are larger, so part of the gap is noise from the wide put quotes at that strike.

## Files

| File | What it does |
|---|---|
| `01_data_collection.py` | Pulls one expiration, runs the parity and executable tests, saves the results |
| `02_relative_parity.py` | Pulls both expirations in the same run and measures each strike against the near-the-money baseline |
| `03_make_charts.py` | Rebuilds the three charts from the saved CSV files |
| `relative_parity_results.csv` | Results of the relative test |
| `parity_results_2027-01-15.csv` | Results of the January run, including the timing artifact |

## How to run

To rebuild the three charts from the saved data, open a terminal in the project folder and run only the chart script:

```bash
python3 -m pip install -r requirements.txt
python3 03_make_charts.py
```

To pull fresh data, run the first two scripts before it:

```bash
python3 01_data_collection.py
python3 02_relative_parity.py
```

- They download live quotes and overwrite the saved CSV files, so the numbers will no longer match the findings above. Each script also saves a quick chart of its own (`parity_test_2027-01-15.png`, `relative_parity.png`) and opens it in a window.
- The expirations are written into the code: `02_relative_parity.py` stops working after December 18, 2026, and `01_data_collection.py` after January 15, 2027, unless you change the dates (in `02_relative_parity.py` they appear twice, in `expiries` and in `colors`). If you change the date in `01_data_collection.py`, change the file name `parity_results_2027-01-15.csv` in `03_make_charts.py` as well.
- Run them during US market hours (9:30 a.m. to 4:00 p.m. Eastern). Outside those hours, quotes are stale or come back as zero bids, which can leave the CSV files empty and make `03_make_charts.py` fail.

## Limitations

- **One stock, two expirations, two data pulls** on November 19, 2026: the January expiration alone at 1:39 p.m. Eastern (the timing example) and both expirations together at 1:44 p.m. Eastern (the relative test). The conclusion is "no arbitrage in this sample," not "arbitrage never exists."
- **Free, delayed data.** Yahoo Finance quotes can lag, which is exactly what created the timing artifact. Professional tests use time-stamped quotes.
- **A relative test.** The final test uses the stock price the options themselves imply, so it checks that the strikes agree with each other. It can't detect a mispricing shared by every strike.
- **Simplified costs.** The executable test includes bid-ask spreads but not commissions, stock-borrowing fees, or the stock's own spread.
- **American options.** Parity holds exactly only for European options, so for US stock options it's a range rather than an equation.

## What I learned

- How no-arbitrage pricing works, and why identical payoffs must have identical prices
- How conversions and reversals hedge with a synthetic stock position
- That a "too good to be true" result is usually a data problem, and how to diagnose one
- How early exercise makes American options differ from the European formula

## Data note

The option quotes come from Yahoo Finance through `yfinance` and are included for educational use only. Nothing here is investment advice.
