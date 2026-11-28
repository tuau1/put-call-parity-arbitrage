import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
from datetime import date

t = yf.Ticker("AAPL")
price = t.history(period="1d", interval="1m")["Close"].iloc[-1]
r = 0.0397   # 3-month Treasury yield (FRED series DTB3)
expiries = ["2026-12-18", "2027-01-15"]

results = []

for expiry in expiries:
    chain = t.option_chain(expiry)

    # Match calls and puts by strike, keep real quotes near the stock price
    pair = chain.calls[["strike", "bid", "ask"]].merge(
        chain.puts[["strike", "bid", "ask"]], on="strike", suffixes=("_call", "_put"))
    pair = pair[(pair["bid_call"] > 0) & (pair["bid_put"] > 0)]
    pair = pair[(pair["strike"] >= price * 0.85) & (pair["strike"] <= price * 1.15)].copy()

    # Mid prices and time to expiry
    pair["call_mid"] = (pair["bid_call"] + pair["ask_call"]) / 2
    pair["put_mid"] = (pair["bid_put"] + pair["ask_put"]) / 2
    T = max((date.fromisoformat(expiry) - date.today()).days, 0) / 365

    # The stock price each strike's options imply
    pair["S_implied"] = pair["call_mid"] - pair["put_mid"] + pair["strike"] * np.exp(-r * T)

    # Baseline: the median implied price for strikes within 3% of the stock price
    near = pair[(pair["strike"] >= price * 0.97) & (pair["strike"] <= price * 1.03)]
    baseline = near["S_implied"].median()

    # Relative gap: how far each strike is from the near-the-money baseline
    pair["relative_gap"] = pair["S_implied"] - baseline
    pair["expiry"] = expiry

    print(f"\nExpiry {expiry} | T = {T:.4f} years")
    print(f"Stock price used: {price:.2f} | Options imply (baseline): {baseline:.2f} "
          f"| Timing shift: {baseline - price:+.2f}")
    print(pair[["strike", "S_implied", "relative_gap"]].round(2).to_string(index=False))

    results.append(pair)

all_results = pd.concat(results)
all_results.to_csv("relative_parity_results.csv", index=False)

# ---------- Chart ----------
colors = {"2026-12-18": "#2a9d8f", "2027-01-15": "#1d3557"}
fig, ax = plt.subplots(figsize=(11, 5.5))

for expiry, group in all_results.groupby("expiry"):
    ax.plot(group["strike"], group["relative_gap"], marker="o",
            color=colors[expiry], label=f"Expiry {expiry}")

ax.axhline(0, color="gray", linewidth=1.2)
ax.axvline(price, color="gray", linestyle="--", linewidth=1)
ax.text(price + 1, ax.get_ylim()[1] * 0.9, "Stock price", color="gray", fontsize=9)
ax.set_title("AAPL put-call parity: each strike vs the near-the-money baseline",
             fontsize=13, fontweight="bold", loc="left")
ax.set_xlabel("Strike ($)")
ax.set_ylabel("Implied stock price minus baseline ($)")
ax.legend()
ax.grid(alpha=0.25)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)

plt.tight_layout()
plt.savefig("relative_parity.png", dpi=200, bbox_inches="tight")
plt.show()