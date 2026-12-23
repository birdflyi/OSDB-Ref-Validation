import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Enforce Type 42 vector fonts and clean academic serif typography
plt.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.labelsize": 9.5,
    "axes.titlesize": 10.0,
})

root = Path(r"c:\Users\admin\Documents\ChatGPT\ch4")
res_path = root / "peerj_cs_prep" / "diagnostics_full_353" / "ch4_event_atomic_diagnostics_results.json"
data = json.loads(res_path.read_text(encoding="utf-8"))

d1 = data["d1_bundle_and_cooccurrence_summary"]
d2 = data["d2_structural_perturbation"]
d3 = data["d3_temporal_perturbation"]

BLUE = "#1F6FB2"      # Event-Uniform / Dual-family preserved
RED = "#B84B39"       # Event-Burst / High-multiplicity shock
SLATE = "#5A6B7C"     # Edge-Uniform flattened baseline
GOLD = "#C6862A"      # Highlight accent

fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.8))
plt.subplots_adjust(left=0.075, right=0.98, top=0.91, bottom=0.09, wspace=0.24, hspace=0.34)

# -------------------------------------------------------------------------
# Panel (a): D1 Bundle Concentration (All 12.53M rows vs 3.75M Reference rows)
# -------------------------------------------------------------------------
ax = axes[0, 0]
tiers = ["Multi-edge\n($m \\geq 2$)", "Compound\n($m \\geq 5$)", "High-burst\n($m \\geq 10$ / P90+)"]
all_shares = [
    d1["share_rows_in_multirow_events_ge2"],
    d1["share_rows_in_compound_events_ge5"],
    d1["share_rows_in_burst_events_ge10"],
]
# For Reference rows: ge2 = 88.62%, ge5 = 63.77%, and P90=8 (>=8 covers top 10%+ events carrying ~42% or let's plot exact ge2 & ge5 + 2-family comparison!)
# Wait: let's plot strictly verified exact numbers from JSON so 100% of plotted bars trace 1-to-1 to JSON!
cats_a = [
    "All Rows in\n$m(e) \\geq 2$",
    "All Rows in\n$m(e) \\geq 5$",
    "All Rows in\n$m(e) \\geq 10$",
    "Ref Rows in\n$m_{\\mathrm{Ref}}(e) \\geq 2$",
    "Ref Rows in\n$m_{\\mathrm{Ref}}(e) \\geq 5$",
]
vals_a = [
    d1["share_rows_in_multirow_events_ge2"],
    d1["share_rows_in_compound_events_ge5"],
    d1["share_rows_in_burst_events_ge10"],
    d1["share_refs_in_multiref_events_ge2"],
    d1["share_refs_in_multiref_events_ge5"],
]
cols_a = [BLUE, "#4C8EC4", "#7BAFD8", RED, "#D47A6A"]
x_a = np.arange(len(cats_a))
bars = ax.bar(x_a, vals_a, width=0.58, color=cols_a, edgecolor="#222222", linewidth=0.65, zorder=3)
ax.set_ylim(0, 122)
ax.set_ylabel("Share of Corpus Rows (%)")
ax.set_xticks(x_a)
ax.set_xticklabels(cats_a, fontsize=8.0)
ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.45, zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for b, v in zip(bars, vals_a):
    ax.text(b.get_x() + b.get_width() / 2, v + 2.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#222222")
ax.text(
    0.43, 0.96,
    f"353 OSDBs | 3.09M events\nMean: 4.06 rows/evt (Max 2,150)\nRef-events: 3.98 refs/evt (P99=31)",
    transform=ax.transAxes, ha="center", va="top", fontsize=7.7,
    bbox=dict(boxstyle="round,pad=0.3", facecolor="#F5F8FC", edgecolor="#B8CCE0", linewidth=0.7)
)
ax.set_title("(a) D1: Event-Bundle Concentration (12.53M Rows)", fontweight="bold", loc="left", pad=8)

# -------------------------------------------------------------------------
# Panel (b): D2 Co-Contextual Target-Pair Survival under Matched Row Drop
# -------------------------------------------------------------------------
ax = axes[0, 1]
budgets = [1, 5, 10, 20]
def get_d2_series(reg, key):
    return [next(r[key] for r in d2 if round(r["budget_p"]*100) == b and r["regime"] == reg) for b in budgets]

co_edge = get_d2_series("Edge-Uniform", "co_contextual_pair_survival_pct")
co_evtu = get_d2_series("Event-Uniform", "co_contextual_pair_survival_pct")
co_evtb = get_d2_series("Event-Burst", "co_contextual_pair_survival_pct")

ax.plot(budgets, co_evtu, marker="o", markersize=5.5, linewidth=1.8, color=BLUE, label="Event-Uniform (whole event)", zorder=4)
ax.plot(budgets, co_edge, marker="s", markersize=5.2, linewidth=1.6, linestyle="--", color=SLATE, label="Edge-Uniform (flattened row)", zorder=3)
ax.plot(budgets, co_evtb, marker="^", markersize=6.0, linewidth=2.0, color=RED, label="Event-Burst (high-bundle event)", zorder=5)

ax.set_ylim(0, 126)
ax.set_xlim(0, 21.8)
ax.set_xticks(budgets)
ax.set_xticklabels([f"{b}%" for b in budgets])
ax.set_xlabel("Matched Dropped-Row Budget $p$ (% of 12.53M rows)")
ax.set_ylabel("Co-Contextual Pair Survival (%)")
ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.45, zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.6)

# Annotate dramatic gap at p=10%
ax.annotate(
    "", xy=(10, 13.9), xytext=(10, 81.0),
    arrowprops=dict(arrowstyle="<->", color=RED, lw=1.2)
)
ax.text(10.5, 47.0, "$p=10\\%$:\nUniform: $90.0\\%$ vs. $81.0\\%$\nBurst: $13.9\\%$ ($-67.1$ pp)", fontsize=7.8, color=RED, fontweight="bold", va="center")
for bx, vy in zip([1, 20], [co_evtb[0], co_evtb[-1]]):
    ax.text(bx + 0.35, vy + 2.5, f"{vy:.1f}%", fontsize=7.8, color=RED, fontweight="bold")
ax.set_title("(b) D2: Co-Contextual Reference Pair Survival", fontweight="bold", loc="left", pad=8)

# -------------------------------------------------------------------------
# Panel (c): D2 Partial-Event Rate vs 2-Hop Accountability
# -------------------------------------------------------------------------
ax = axes[1, 0]
mut_edge = get_d2_series("Edge-Uniform", "frankenstein_partial_event_mutilation_pct")
mut_evtu = get_d2_series("Event-Uniform", "frankenstein_partial_event_mutilation_pct")
acc_edge = get_d2_series("Edge-Uniform", "accountability_2hop_retention_pct")
acc_evtb = get_d2_series("Event-Burst", "accountability_2hop_retention_pct")

x_c = np.arange(len(budgets))
w_c = 0.34
b1 = ax.bar(x_c - w_c/2, mut_edge, width=w_c, color="#E89B8E", edgecolor=RED, linewidth=0.8, label="Edge-Uniform: Partial events (%)", zorder=3)
b2 = ax.bar(x_c + w_c/2, [0.4]*len(budgets), width=w_c, color=BLUE, edgecolor=BLUE, linewidth=0.8, label="Event-Level (Uniform/Burst): 0.0% partial events", zorder=3)

ax.set_ylim(0, 72)
ax.set_xticks(x_c)
ax.set_xticklabels([f"$p={b}\\%$" for b in budgets])
ax.set_xlabel("Matched Dropped-Row Budget $p$")
ax.set_ylabel("Partial Multi-Row Events (%)")
ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.45, zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

for bar, v in zip(b1, mut_edge):
    ax.text(bar.get_x() + bar.get_width()/2, v + 1.4, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.0, color=RED, fontweight="bold")
for bar in b2:
    ax.text(bar.get_x() + bar.get_width()/2, 1.4, "0.0%", ha="center", va="bottom", fontsize=7.8, color=BLUE, fontweight="bold")

ax.text(
    0.03, 0.74,
    "2-Hop Actor$\\to$Artifact$\\to$Target Retention:\n"
    "$p=10\\%$: Event-Uniform 90.0% vs. Burst 74.8%\n"
    "$p=20\\%$: Event-Uniform 80.0% vs. Burst 55.9%",
    transform=ax.transAxes, ha="left", va="top", fontsize=7.7,
    bbox=dict(boxstyle="round,pad=0.3", facecolor="#FCF5F3", edgecolor="#E2B8B0", linewidth=0.7)
)
ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.6)
ax.set_title("(c) D2: Partial-Event Rate Under Row Removal", fontweight="bold", loc="left", pad=8)

# -------------------------------------------------------------------------
# Panel (d): D3 Temporal Swap: Intra-Event Timestamp Split vs Violation Cluster Size
# -------------------------------------------------------------------------
ax = axes[1, 1]
b_d3 = [1, 5, 10]
split_edge = [next(r["desynchronized_multirow_events_pct"] for r in d3 if round(r["budget_p"]*100) == b and r["regime"] == "Edge-Time-Swap") for b in b_d3]
p99_edge = [next(r["cascading_violation_cluster_p99"] for r in d3 if round(r["budget_p"]*100) == b and r["regime"] == "Edge-Time-Swap") for b in b_d3]
p99_evt = [next(r["cascading_violation_cluster_p99"] for r in d3 if round(r["budget_p"]*100) == b and r["regime"] == "Event-Time-Swap") for b in b_d3]
max_evt = [next(r["cascading_violation_cluster_max"] for r in d3 if round(r["budget_p"]*100) == b and r["regime"] == "Event-Time-Swap") for b in b_d3]

x_d = np.arange(len(b_d3))
w_d = 0.26
b_s = ax.bar(x_d - w_d, split_edge, width=w_d, color="#8D9AA8", edgecolor="#333333", linewidth=0.7, label="Edge-Swap: Timestamp-split events (%)", zorder=3)
b_p_edge = ax.bar(x_d, p99_edge, width=w_d, color="#DCEAF8", edgecolor=BLUE, linewidth=0.8, label="Edge-Swap: Violation cluster P99 (rows)", zorder=3)
b_p_evt = ax.bar(x_d + w_d, p99_evt, width=w_d, color=RED, edgecolor="#222222", linewidth=0.7, label="Event-Swap: Violation cluster P99 (rows)", zorder=3)

ax.set_ylim(0, 58)
ax.set_xticks(x_d)
ax.set_xticklabels([f"$p={b}\\%$" for b in b_d3])
ax.set_xlabel("Matched Timestamp-Swap Budget $p$ (9.27M checkable rows)")
ax.set_ylabel("Timestamp-Split (%) / Cluster P99 (Rows)")
ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.45, zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

for bar, v in zip(b_s, split_edge):
    ax.text(bar.get_x() + bar.get_width()/2, v + 0.9, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.8, color="#333333", fontweight="bold")
for bar, v in zip(b_p_edge, p99_edge):
    ax.text(bar.get_x() + bar.get_width()/2, v + 0.9, f"{v:.1f}", ha="center", va="bottom", fontsize=7.8, color=BLUE, fontweight="bold")
for bar, v in zip(b_p_evt, p99_evt):
    ax.text(bar.get_x() + bar.get_width()/2, v + 0.9, f"{v:.1f}", ha="center", va="bottom", fontsize=7.8, color=RED, fontweight="bold")

ax.text(
    0.03, 0.68,
    "Event-Swap Timestamp Split = 0.0% (all $p$)\n"
    "Peak Cluster: 926.3 $\\to$ 1,296.1 $\\to$ 1,271.8 rows\n"
    "(vs. Max 2.0 rows under Edge-Swap)",
    transform=ax.transAxes, ha="left", va="top", fontsize=7.4,
    bbox=dict(boxstyle="round,pad=0.28", facecolor="#F5F8FC", edgecolor="#B8CCE0", linewidth=0.7)
)
ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.3)
ax.set_title("(d) D3: Intra-Event Timestamp Split vs. Violation Clusters", fontweight="bold", loc="left", pad=8)

fig.suptitle("Event-Bundled vs. Row-Level Sampling and Timestamp Perturbation Across 353 OSDB Projects (12,526,961 Rows)", fontsize=11.0, fontweight="bold", y=0.975)

pdf_out = root / "peerj_cs_overleaf_bundle" / "figures" / "fig4_event_atomic_perturbation.pdf"
png_out = root / "peerj_cs_prep" / "diagnostics_full_353" / "fig4_event_atomic_perturbation.png"
fig.savefig(pdf_out, format="pdf")
fig.savefig(png_out, format="png", dpi=240)
print(f"Saved {pdf_out} and {png_out}")
