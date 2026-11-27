import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. Load & Prepare Audit Data
# ---------------------------------------------------------
DATA_PATH = "/content/workflow_audit.csv"
CHARTS_DIR = "/content/charts"
os.makedirs(CHARTS_DIR, exist_ok=True)

df = pd.read_csv(DATA_PATH)
df["is_flagged"] = df["flag_triggered"].astype(int)
df["is_approved"] = (df["outcome_status"] == "Approved / Completed").astype(int)
df["period_window"] = np.where(df["week_index"] >= 9, "Late (W9-W12)", "Early/Mid (W1-W8)")

# ---------------------------------------------------------
# 2. Descriptive Summaries
# ---------------------------------------------------------
mode_summary = (
    df.groupby("workflow_mode", observed=False)
    .agg(
        cases=("case_id", "count"),
        median_mins=("processing_minutes", "median"),
        iqr_mins=("processing_minutes", lambda s: np.percentile(s, 75) - np.percentile(s, 25)),
        median_quality=("quality_score", "median"),
        flag_rate=("is_flagged", "mean"),
        approval_rate=("is_approved", "mean"),
        total_net_value=("net_value_usd", "sum"),
    )
)

tier_summary = (
    df.groupby("complexity_tier", observed=False)
    .agg(
        cases=("case_id", "count"),
        median_quality=("quality_score", "median"),
        flag_rate=("is_flagged", "mean"),
        approval_rate=("is_approved", "mean"),
        total_net_value=("net_value_usd", "sum"),
    )
    .reindex(["Standard", "Complex", "Edge Case"])
)

drift_summary = (
    df.groupby(["workflow_mode", "period_window"], observed=False)
    .agg(
        cases=("case_id", "count"),
        median_quality=("quality_score", "median"),
        flag_rate=("is_flagged", "mean"),
        approval_rate=("is_approved", "mean"),
    )
)

# ---------------------------------------------------------
# 3. Statistical Hypothesis Tests & Effect Sizes
# ---------------------------------------------------------
# Test 1: Mann-Whitney U on processing_minutes (AI Automated vs Manual Review)
ai_mins = df.loc[df["workflow_mode"] == "AI Automated", "processing_minutes"]
man_mins = df.loc[df["workflow_mode"] == "Manual Review", "processing_minutes"]
u_stat, p_mw = stats.mannwhitneyu(ai_mins, man_mins, alternative="two-sided")
n_ai, n_man = len(ai_mins), len(man_mins)
# Rank-biserial correlation r (positive => AI Automated tends to have lower ranks/faster time)
rank_biserial_r = 1 - (2 * u_stat) / (n_ai * n_man)

# Test 2: Chi-Square (with Fisher exact fallback if min expected < 5) on workflow_mode x flag_triggered
ct_flag = pd.crosstab(df["workflow_mode"], df["is_flagged"])
chi2_stat, p_chi2, dof_chi2, expected_flag = stats.chi2_contingency(ct_flag)
min_exp_flag = expected_flag.min()
n_flag_total = ct_flag.to_numpy().sum()
min_dim_flag = min(ct_flag.shape) - 1
cramers_v_flag = np.sqrt(chi2_stat / (n_flag_total * min_dim_flag))

fisher_odds, fisher_p = (None, None)
if ct_flag.shape == (2, 2):
    fisher_odds, fisher_p = stats.fisher_exact(ct_flag)

# Test 3: Kruskal-Wallis on quality_score across complexity_tier + Epsilon-Squared
g_std = df.loc[df["complexity_tier"] == "Standard", "quality_score"]
g_cmp = df.loc[df["complexity_tier"] == "Complex", "quality_score"]
g_edg = df.loc[df["complexity_tier"] == "Edge Case", "quality_score"]
kw_stat, p_kw = stats.kruskal(g_std, g_cmp, g_edg)
k_groups = 3
n_kw = len(df)
epsilon_sq = (kw_stat - k_groups + 1) / (n_kw - k_groups)

# Drift check (AI Automated: Early/Mid vs Late W9-W12 quality & flag rate)
ai_early_q = df.loc[(df["workflow_mode"] == "AI Automated") & (df["period_window"] == "Early/Mid (W1-W8)"), "quality_score"]
ai_late_q = df.loc[(df["workflow_mode"] == "AI Automated") & (df["period_window"] == "Late (W9-W12)"), "quality_score"]
u_drift_q, p_drift_q = stats.mannwhitneyu(ai_early_q, ai_late_q, alternative="two-sided")

ct_ai_drift = pd.crosstab(
    df.loc[df["workflow_mode"] == "AI Automated", "period_window"],
    df.loc[df["workflow_mode"] == "AI Automated", "is_flagged"],
)
chi2_drift_f, p_drift_f, _, _ = stats.chi2_contingency(ct_ai_drift)

print("=" * 72)
print("AI / AUTOMATION WORKFLOW QUALITY, DRIFT & OUTCOME AUDIT REPORT")
print("=" * 72)
print(f"Total Cases Audited : {len(df)}")
print(f"Overall Flag Rate   : {df['is_flagged'].mean():.1%}")
print(f"Overall Approval    : {df['is_approved'].mean():.1%}")
print(f"Total Net Value ($) : ${df['net_value_usd'].sum():,.2f}")

print("\n--- WORKFLOW MODE SUMMARY ---")
print(mode_summary.to_string(float_format=lambda x: f"{x:.2f}"))

print("\n--- COMPLEXITY TIER SUMMARY ---")
print(tier_summary.to_string(float_format=lambda x: f"{x:.2f}"))

print("\n--- TEMPORAL DRIFT CHECK (EARLY/MID W1-8 VS LATE W9-12) ---")
print(drift_summary.to_string(float_format=lambda x: f"{x:.2f}"))

print("\n--- HYPOTHESIS TEST RESULTS ---")
print(f"1. Mann-Whitney U (Processing Minutes: AI vs Manual):")
print(f"   AI median = {ai_mins.median():.2f} min (n={n_ai}) | Manual median = {man_mins.median():.2f} min (n={n_man})")
print(f"   U = {u_stat:.1f}, p = {p_mw:.4e}, Rank-Biserial r = {rank_biserial_r:.4f}")

print(f"\n2. Chi-Square Test (Workflow Mode x Flag Triggered):")
print(f"   Chi2 = {chi2_stat:.4f}, df = {dof_chi2}, p = {p_chi2:.4f}, Cramer's V = {cramers_v_flag:.4f}")
print(f"   Min Expected Cell Count = {min_exp_flag:.2f}")
if fisher_p is not None:
    print(f"   2x2 Fisher Exact Odds Ratio = {fisher_odds:.4f}, p = {fisher_p:.4f}")

print(f"\n3. Kruskal-Wallis Test (Quality Score across Complexity Tiers):")
print(f"   H = {kw_stat:.4f}, df = {k_groups - 1}, p = {p_kw:.4e}, Epsilon-Squared = {epsilon_sq:.4f}")

print(f"\n4. Drift Diagnostic (AI Automated: W1-W8 vs W9-W12):")
print(f"   Quality score Mann-Whitney U = {u_drift_q:.1f}, p = {p_drift_q:.4f} (Early med={ai_early_q.median():.1f}, Late med={ai_late_q.median():.1f})")
print(f"   Flag rate Chi2 = {chi2_drift_f:.4f}, p = {p_drift_f:.4f}")
print("=" * 72)

# ---------------------------------------------------------
# 4. Presentation Charts (Dark Editorial + Gold Accent)
# ---------------------------------------------------------
plt.rcParams.update({
    "figure.facecolor": "#111111",
    "axes.facecolor": "#181818",
    "axes.edgecolor": "#3A3324",
    "axes.labelcolor": "#F3EFE6",
    "xtick.color": "#D6CFC2",
    "ytick.color": "#D6CFC2",
    "text.color": "#F3EFE6",
    "font.size": 10,
    "axes.titleweight": "bold",
    "axes.titlesize": 12.5,
})
GOLD = "#D4AF37"
MUTED_GOLD = "#8E762A"
SLATE = "#6E7681"
CREAM = "#F3EFE6"

# Chart 1: Processing Time Distribution by Workflow Mode
fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=300)
bp1 = ax.boxplot(
    [ai_mins, man_mins],
    tick_labels=["AI Automated", "Manual Review"],
    patch_artist=True,
    widths=0.42,
    medianprops=dict(color="#111111", linewidth=2),
    whiskerprops=dict(color=CREAM, linewidth=1.2),
    capprops=dict(color=CREAM, linewidth=1.2),
    flierprops=dict(marker="o", markerfacecolor=GOLD, markeredgecolor=CREAM, markersize=5, alpha=0.85),
)
for patch, col in zip(bp1["boxes"], [GOLD, SLATE]):
    patch.set_facecolor(col)
    patch.set_alpha(0.9)
ax.set_ylabel("Processing Time (Minutes)")
ax.set_title(f"Processing Time by Workflow Mode (Mann-Whitney p = {p_mw:.2e})")
ax.grid(axis="y", linestyle="--", alpha=0.2, color=CREAM)
fig.tight_layout()
fig.savefig(os.path.join(CHARTS_DIR, "01_processing_time_by_mode.png"))
plt.close(fig)

# Chart 2: Flag Rate & Approval Rate by Workflow Mode
fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=300)
modes = ["AI Automated", "Manual Review"]
flag_pcts = [mode_summary.loc[m, "flag_rate"] * 100 for m in modes]
appr_pcts = [mode_summary.loc[m, "approval_rate"] * 100 for m in modes]
x = np.arange(len(modes))
w = 0.34
b_flag = ax.bar(x - w / 2, flag_pcts, w, label="Flagged / Escalated (%)", color=MUTED_GOLD)
b_appr = ax.bar(x + w / 2, appr_pcts, w, label="Approved / Completed (%)", color=GOLD)
ax.set_xticks(x)
ax.set_xticklabels(modes)
ax.set_ylim(0, 115)
ax.set_ylabel("Share of Cases (%)")
ax.set_title(f"Escalation Flag Rate vs. Approval Rate (Chi2 p = {p_chi2:.4f})")
ax.legend(loc="upper right", frameon=True, facecolor="#111111", edgecolor="#3A3324")
ax.grid(axis="y", linestyle="--", alpha=0.2, color=CREAM)
for bars, col in [(b_flag, CREAM), (b_appr, GOLD)]:
    for bar in bars:
        val = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5, color=col)
fig.tight_layout()
fig.savefig(os.path.join(CHARTS_DIR, "02_flags_and_approval_by_mode.png"))
plt.close(fig)

# Chart 3: Quality Score by Complexity Tier
fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=300)
tiers = ["Standard", "Complex", "Edge Case"]
tier_data = [df.loc[df["complexity_tier"] == t, "quality_score"] for t in tiers]
bp3 = ax.boxplot(
    tier_data,
    tick_labels=tiers,
    patch_artist=True,
    widths=0.44,
    medianprops=dict(color="#111111", linewidth=2),
    whiskerprops=dict(color=CREAM, linewidth=1.2),
    capprops=dict(color=CREAM, linewidth=1.2),
    flierprops=dict(marker="o", markerfacecolor=GOLD, markeredgecolor=CREAM, markersize=5, alpha=0.85),
)
for patch, col in zip(bp3["boxes"], [GOLD, MUTED_GOLD, SLATE]):
    patch.set_facecolor(col)
    patch.set_alpha(0.9)
ax.set_ylabel("Quality / Verification Score (0-100)")
ax.set_title(f"Quality Score Across Complexity Tiers (Kruskal-Wallis p = {p_kw:.2e})")
ax.grid(axis="y", linestyle="--", alpha=0.2, color=CREAM)
fig.tight_layout()
fig.savefig(os.path.join(CHARTS_DIR, "03_quality_by_complexity_tier.png"))
plt.close(fig)

# Chart 4: Temporal Drift Check (AI Automated Flag Rate: Early/Mid vs Late Weeks)
fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=300)
ai_drift_df = (
    df[df["workflow_mode"] == "AI Automated"]
    .groupby("period_window", observed=False)
    .agg(flag_rate=("is_flagged", "mean"), med_q=("quality_score", "median"), n=("case_id", "count"))
    .reindex(["Early/Mid (W1-W8)", "Late (W9-W12)"])
)
x_d = np.arange(len(ai_drift_df))
bars_d = ax.bar(x_d, ai_drift_df["flag_rate"] * 100, color=[MUTED_GOLD, GOLD], width=0.45)
ax.set_xticks(x_d)
ax.set_xticklabels(ai_drift_df.index)
ax.set_ylim(0, max(ai_drift_df["flag_rate"].max() * 100 + 18, 55))
ax.set_ylabel("AI Flagged / Escalated Rate (%)")
ax.set_title("AI Automated Drift Check: Flag Rate (W1-W8 vs. W9-W12)")
ax.grid(axis="y", linestyle="--", alpha=0.2, color=CREAM)
for bar, (_, row) in zip(bars_d, ai_drift_df.iterrows()):
    pct = row["flag_rate"] * 100
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        pct + 2.0,
        f"{pct:.1f}% (Med Q: {row['med_q']:.1f}, n={int(row['n'])})",
        ha="center",
        va="bottom",
        fontsize=8.5,
        color=CREAM,
    )
fig.tight_layout()
fig.savefig(os.path.join(CHARTS_DIR, "04_ai_drift_flag_rate.png"))
plt.close(fig)

print("Charts saved in /content/charts:", sorted(os.listdir(CHARTS_DIR)))