import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
from datetime import date

# ---------- Part 1: Get the data ----------
t = yf.Ticker("AAPL")

print("Available expirations:", t.options)
expiry = "2027-01-15"   # January 2027 expiration

chain = t.option_chain(expiry)
calls = chain.calls
puts = chain.puts

# Latest 1-minute stock price, to be as close in time to the option quotes as possible
# (Yahoo's free option quotes can still lag behind it: see the timing check in the README)
price = t.history(period="1d", interval="1m")["Close"].iloc[-1]

# Dividend check: is there an ex-dividend date between today and this expiration?
print("\nCalendar:", t.calendar)
print("Last dividends:\n", t.dividends.tail(4))

# ---------- Part 2: Put-call parity check ----------

# 1) Put each call next to the put with the same strike
pair = calls[["strike", "bid", "ask"]].merge(
    puts[["strike", "bid", "ask"]], on="strike", suffixes=("_call", "_put"))

# 1b) Keep only real quotes, and strikes within 15% of the stock price
pair = pair[(pair["bid_call"] > 0) & (pair["bid_put"] > 0)]
pair = pair[(pair["strike"] >= price * 0.85) & (pair["strike"] <= price * 1.15)]
pair = pair.reset_index(drop=True)
print("\nPairs kept:", len(pair), "| Stock price used:", round(price, 2))

# 2) Use the middle of bid and ask (lastPrice can be an old trade)
pair["call_mid"] = (pair["bid_call"] + pair["ask_call"]) / 2
pair["put_mid"] = (pair["bid_put"] + pair["ask_put"]) / 2

# 3) Time to expiry in years, and the risk-free rate
T = max((date.fromisoformat(expiry) - date.today()).days, 0) / 365
r = 0.0397   # 3-month Treasury yield (FRED series DTB3); update if it changes

# 4) Put-call parity: C - P should be close to S - K * e^(-rT)
pair["C_minus_P"] = pair["call_mid"] - pair["put_mid"]
pair["S_minus_PV_K"] = price - pair["strike"] * np.exp(-r * T)
pair["gap"] = pair["C_minus_P"] - pair["S_minus_PV_K"]

print("\nT =", round(T, 4), "years, r =", r)
print(pair[["strike", "call_mid", "put_mid", "C_minus_P", "S_minus_PV_K", "gap"]].round(2))

# 5) Profit per share if you actually trade at bid/ask
PV_K = pair["strike"] * np.exp(-r * T)
pair["conversion"] = pair["bid_call"] - pair["ask_put"] - price + PV_K   # sell call, buy put, buy stock
pair["reversal"]   = price - PV_K - pair["ask_call"] + pair["bid_put"]   # buy call, sell put, short stock
print(pair[["strike", "gap", "conversion", "reversal"]].round(2))

pair["S_implied"] = pair["C_minus_P"] + pair["strike"] * np.exp(-r * T)
print(pair[["strike", "S_implied"]].round(2))

# Save the results table for the README
pair.to_csv(f"parity_results_{expiry}.csv", index=False)

# ---------- Part 3: Chart ----------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

# Left: the parity gap at mid prices
ax1.axhline(0, color="#1d3557", linewidth=1.2)
ax1.scatter(pair["strike"], pair["gap"], color="#2a9d8f", s=40)
ax1.axvline(price, color="gray", linestyle="--", linewidth=1)
ax1.set_title("Parity gap at mid prices", fontweight="bold", loc="left")
ax1.set_xlabel("Strike ($)")
ax1.set_ylabel("Gap ($)")

# Right: profit if you actually trade at bid/ask
ax2.axhline(0, color="#e63946", linewidth=1.2, label="Break-even")
ax2.plot(pair["strike"], pair["conversion"], marker="o", color="#1d3557", label="Conversion")
ax2.plot(pair["strike"], pair["reversal"], marker="o", color="#2a9d8f", label="Reversal")
ax2.axvline(price, color="gray", linestyle="--", linewidth=1)
ax2.set_title("Profit after bid/ask costs", fontweight="bold", loc="left")
ax2.set_xlabel("Strike ($)")
ax2.set_ylabel("Profit per share ($)")
ax2.legend()

for ax in (ax1, ax2):
    ax.grid(alpha=0.25)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)

fig.suptitle(f"AAPL put-call parity test, expiry {expiry}", fontsize=14, fontweight="bold", x=0.06, ha="left")
plt.tight_layout()
plt.savefig(f"parity_test_{expiry}.png", dpi=200, bbox_inches="tight")
plt.show()