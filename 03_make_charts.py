"""
Regenerate the three README charts from the saved CSV files, in one consistent design.

Needs (in the same folder):
    relative_parity_results.csv       saved by 02_relative_parity.py
    parity_results_2027-01-15.csv     saved by 01_data_collection.py (January run with S_implied)

Saves (in the charts/ folder):
    01_early_exercise_effect.png
    02_timing_artifact.png
    03_no_arbitrage_after_costs.png
"""

import os

import pandas as pd
import matplotlib.pyplot as plt

CHARTS = "charts"   # the PNGs are saved here, where the README shows them from
os.makedirs(CHARTS, exist_ok=True)

# ---------- Design: one palette and style for every chart ----------
BG      = "#FBFAF7"   # warm off-white background
INK     = "#1F2933"   # titles and main text
MUTED   = "#7B8794"   # labels, notes, reference lines
GRID    = "#E4E7EB"
NAVY    = "#1D3557"
TEAL    = "#2A9D8F"
CORAL   = "#E76F51"
GOLD    = "#E9C46A"
LINE_COLORS = [TEAL, NAVY, CORAL, GOLD]

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "font.family": "sans-serif", "font.size": 10.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": MUTED, "axes.labelsize": 10.5,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 1,
    "legend.frameon": False,
})


def money(x):
    """Format a number as -$1.46 / +$0.25 instead of $-1.46."""
    return f"{'-' if x < 0 else '+'}${abs(x):.2f}"


def titles(fig, title, subtitle):
    fig.text(0.012, 0.985, title, fontsize=15, fontweight="bold", color=INK, ha="left", va="top")
    fig.text(0.012, 0.925, subtitle, fontsize=10.5, color=MUTED, ha="left", va="top")


def source(fig, text):
    fig.text(0.012, 0.01, text, fontsize=8.5, color=MUTED, ha="left", va="bottom")


def end_labels(ax, items, min_gap):
    """items: list of (x, y, text, color). Nudges labels apart so they don't overlap."""
    items = sorted(items, key=lambda i: i[1])
    ys = [i[1] for i in items]
    for k in range(1, len(ys)):
        if ys[k] - ys[k - 1] < min_gap:
            ys[k] = ys[k - 1] + min_gap
    for (x, _, text, color), y in zip(items, ys):
        ax.text(x, y, text, color=color, fontsize=9.5, fontweight="bold", va="center")


def finish(fig, filename):
    fig.subplots_adjust(top=0.84, bottom=0.14, left=0.07, right=0.97)
    fig.savefig(os.path.join(CHARTS, filename), dpi=220)
    plt.close(fig)


# ---------- Load the saved results ----------
rel = pd.read_csv("relative_parity_results.csv")
jan = pd.read_csv("parity_results_2027-01-15.csv").sort_values("strike")

rel["baseline"] = rel["S_implied"] - rel["relative_gap"]           # options-implied stock price
rel["PV_K"] = rel["S_implied"] - rel["call_mid"] + rel["put_mid"]  # from S_implied = C - P + PV(K)
expiries = sorted(rel["expiry"].unique())


# ---------- Chart 1: early-exercise effect ----------
fig, ax = plt.subplots(figsize=(11.5, 6.2))
titles(fig, "Put-call parity holds near the money, and early exercise shows up at high strikes",
       "Implied AAPL price minus the near-the-money baseline.\n"
       "The drop at high strikes reflects the early-exercise value of American puts (plus quote noise), larger with more time.")

ax.axhspan(-0.3, 0.3, color=TEAL, alpha=0.09, lw=0)
ax.axhline(0, color=MUTED, lw=1)
ntm_price = rel[rel["expiry"] == expiries[0]]["baseline"].iloc[0]
ax.axvline(ntm_price, color=MUTED, ls=(0, (4, 4)), lw=1)

labels = []
for expiry, color in zip(expiries, LINE_COLORS):
    g = rel[rel["expiry"] == expiry].sort_values("strike")
    ax.plot(g["strike"], g["relative_gap"], color=color, lw=2.4, marker="o", ms=6,
            markeredgecolor="white", markeredgewidth=1.2, zorder=3)
    last = g.iloc[-1]
    labels.append((last["strike"] + 1.5, last["relative_gap"], f"Expires {expiry}", color))
end_labels(ax, labels, min_gap=(rel["relative_gap"].max() - rel["relative_gap"].min()) * 0.09)

ymin = rel["relative_gap"].min() - 0.45
ax.set_ylim(ymin, 0.75)
ax.set_xlim(rel["strike"].min() - 3, rel["strike"].max() + 24)
ax.text(rel["strike"].min(), 0.4, "Within ±$0.30: parity holds", color=TEAL, fontsize=9.5, fontweight="bold")
ax.text(ntm_price + 1.2, 0.62, f"Implied stock price ≈ ${ntm_price:.2f} (expiry {expiries[0]})", color=MUTED, fontsize=9)

ax.set_xlabel("Strike ($)")
ax.set_ylabel("Implied price minus baseline ($)")
source(fig, "Source: Yahoo Finance option quotes via yfinance. Baseline = median implied price for strikes within 3% of the stock price.")
finish(fig, "01_early_exercise_effect.png")


# ---------- Chart 2: the timing artifact (January run) ----------
pv_k_jan = jan["S_implied"] - jan["C_minus_P"]
price_used = (jan["S_minus_PV_K"] + pv_k_jan).iloc[0]
near = jan[(jan["strike"] >= price_used * 0.97) & (jan["strike"] <= price_used * 1.03)]
shift = near["S_implied"].median() - price_used

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.8), gridspec_kw={"wspace": 0.22})
titles(fig, "An apparent arbitrage that came from delayed data",
       "January 15, 2027 expiry. The stock price and option quotes were from different moments, so the profits aren't real.")

a1.axhline(price_used, color=CORAL, lw=2.4)
a1.text(jan["strike"].min(), price_used + 0.12, f"Stock price fed into the formula: ${price_used:.2f}",
        color=CORAL, fontsize=9.5, fontweight="bold")
a1.scatter(jan["strike"], jan["S_implied"], color=NAVY, s=46, edgecolor="white", lw=1.2, zorder=3)
a1.set_ylim(jan["S_implied"].min() - 0.6, price_used + 0.8)
a1.set_title(f"The options imply a stock price ${abs(shift):.2f} " + ("lower" if shift < 0 else "higher"), color=INK, fontsize=11.5,
             fontweight="bold", loc="left", pad=10)
a1.set_xlabel("Strike ($)")
a1.set_ylabel("Stock price ($)")

bar_colors = [GOLD if v > 0 else GRID for v in jan["reversal"]]
a2.bar(jan["strike"], jan["reversal"], width=3.6, color=bar_colors, edgecolor="none")
a2.axhline(0, color=MUTED, lw=1)
a2.set_title('Which makes reversals look "profitable"', color=INK, fontsize=11.5,
             fontweight="bold", loc="left", pad=10)
a2.set_xlabel("Strike ($)")
a2.set_ylabel("Apparent reversal profit per share ($)")
source(fig, "Source: Yahoo Finance option quotes via yfinance. Left: mid prices, implied price = C − P + K·e⁻ʳᵀ. Right: buying at the ask, selling at the bid.")
fig.subplots_adjust(top=0.80, bottom=0.14, left=0.07, right=0.97)
fig.savefig(os.path.join(CHARTS, "02_timing_artifact.png"), dpi=220)
plt.close(fig)


# ---------- Chart 3: no arbitrage after costs (timing removed) ----------
rel["conversion"] = rel["bid_call"] - rel["ask_put"] - rel["baseline"] + rel["PV_K"]
rel["reversal"] = rel["baseline"] - rel["PV_K"] - rel["ask_call"] + rel["bid_put"]

first = expiries[0]
g = rel[rel["expiry"] == first].sort_values("strike")

# Strikes where early exercise matters: the put is in the money (strike above the implied stock price)
# and the implied price is clearly below the baseline. There, a "profitable" reversal isn't riskless,
# because the short American put can be exercised early
early = (g["relative_gap"] < -0.3) & (g["strike"] > g["baseline"])
profit = (g["conversion"] > 0) | (g["reversal"] > 0)
n_riskless = int((profit & ~early).sum())
n_early = int((profit & early).sum())
top = max(0.7, g[["conversion", "reversal"]].max().max() + 0.3)

fig, ax = plt.subplots(figsize=(11.5, 6.2))
subtitle = f"Profit per share of each trade at real bid/ask prices, expiry {first}."
if n_early > 0:
    subtitle += "\nIn the shaded strikes, reversals sell American puts that can be exercised early, so they aren't riskless."
titles(fig, "No riskless arbitrage after trading costs" if n_riskless == 0
       else f"Almost no arbitrage after trading costs ({n_riskless} small exception{'s' if n_riskless != 1 else ''})", subtitle)

ax.axhspan(0, top, color=TEAL, alpha=0.08, lw=0)
ax.axhline(0, color=CORAL, lw=2)
ax.text(g["strike"].min(), top * 0.55, "Profit zone", color=TEAL, fontsize=10.5, fontweight="bold")
ax.text(g["strike"].min(), 0.07, "Break-even", color=CORAL, fontsize=9, fontweight="bold")

if early.any():
    first_early = g.loc[early, "strike"].min()
    ax.axvspan(first_early - 2.5, g["strike"].max() + 2.5, color=GOLD, alpha=0.12, lw=0)
    ax.text(first_early - 1.5, top * 0.86, "Early-exercise strikes", color="#B08900", fontsize=9, fontweight="bold")

labels = []
for col, color, label in [("conversion", NAVY, "Conversion (sell call, buy put, buy stock)"),
                          ("reversal", TEAL, "Reversal (buy call, sell put, short stock)")]:
    ax.plot(g["strike"], g[col], color=color, lw=2.4, marker="o", ms=6,
            markeredgecolor="white", markeredgewidth=1.2, zorder=3)
    last = g.iloc[-1]
    labels.append((last["strike"] + 1.5, last[col], label.replace(" (", "\n("), color))
low = min(g["conversion"].min(), g["reversal"].min()) - 0.4
end_labels(ax, labels, min_gap=(top - low) * 0.12)

ax.set_ylim(low, top)
ax.set_xlim(g["strike"].min() - 3, g["strike"].max() + 32)
ax.set_xlabel("Strike ($)")
ax.set_ylabel("Profit per share ($)")
source(fig, "Buying at the ask, selling at the bid, using the options-implied stock price (removes the timing mismatch).")
finish(fig, "03_no_arbitrage_after_costs.png")

print("Saved 01_early_exercise_effect.png, 02_timing_artifact.png, 03_no_arbitrage_after_costs.png in charts/")
print(f"Timing shift in the January file: {money(shift)}")
print(f"Profitable trades after costs ({first}): {n_riskless} near the money, {n_early} at early-exercise strikes")
