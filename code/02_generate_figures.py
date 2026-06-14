#!/usr/bin/env python3
"""
Generate manuscript figures from processed analysis outputs.
Run 01_prepare_and_analyse.py first.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

def main():
    monthly = pd.read_csv(OUT / "monthly_reporting_counts.csv")
    theme_summary = pd.read_csv(OUT / "theme_summary.csv").sort_values("share_percent", ascending=True)
    monthly_theme = pd.read_csv(OUT / "monthly_theme_share.csv")
    jsd = pd.read_csv(OUT / "jensen_shannon_divergence.csv")
    domains = pd.read_csv(OUT / "source_domain_counts.csv")

    # Figure 1: temporal dynamics
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    x = np.arange(len(monthly))
    axes[0].bar(x, monthly["records"])
    axes[0].set_ylabel("Records")
    axes[1].plot(x, monthly["records"], alpha=0.35, label="Monthly count")
    axes[1].plot(x, monthly["moving_average_3m"], label="Three-month moving average")
    axes[1].set_ylabel("Records")
    axes[1].legend(frameon=False)
    axes[2].bar(x, monthly["pct_change"].fillna(0))
    axes[2].axhline(0, linewidth=0.8)
    axes[2].set_ylabel("Change (%)")
    axes[2].set_xlabel("Month")
    tick_idx = np.arange(0, len(monthly), max(1, len(monthly)//8))
    axes[2].set_xticks(tick_idx)
    axes[2].set_xticklabels(monthly["month"].iloc[tick_idx], rotation=45, ha="right")
    for ax in axes:
        ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "figure_1_temporal_dynamics.png", dpi=300)
    plt.close(fig)

    # Figure 2: thematic distribution
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hlines(theme_summary["theme"], 0, theme_summary["share_percent"])
    ax.scatter(theme_summary["share_percent"], theme_summary["theme"],
               s=np.maximum(theme_summary["count"] / 8, 30))
    for _, r in theme_summary.iterrows():
        ax.text(r["share_percent"] + 0.2, r["theme"], f"{r['share_percent']:.1f}%  n={int(r['count'])}",
                va="center", fontsize=8)
    ax.set_xlabel("Share of all records (%)")
    ax.grid(True, axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "figure_2_thematic_distribution.png", dpi=300)
    plt.close(fig)

    # Figure 3: temporal shifts
    themes = [c for c in monthly_theme.columns if c != "month"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    mat = monthly_theme[themes].to_numpy().T
    im = axes[0,0].imshow(mat, aspect="auto")
    axes[0,0].set_yticks(np.arange(len(themes)))
    axes[0,0].set_yticklabels(themes, fontsize=7)
    axes[0,0].set_title("Monthly theme shares")
    plt.colorbar(im, ax=axes[0,0], fraction=0.046, pad=0.04)

    top5 = theme_summary.sort_values("share_percent", ascending=False)["theme"].head(5).tolist()
    for t in top5:
        axes[0,1].plot(monthly_theme["month"], monthly_theme[t].rolling(3, center=True, min_periods=1).mean(), label=t)
    axes[0,1].set_xticks(np.arange(0, len(monthly_theme), max(1, len(monthly_theme)//6)))
    axes[0,1].set_xticklabels(monthly_theme["month"].iloc[::max(1, len(monthly_theme)//6)], rotation=45, ha="right")
    axes[0,1].set_ylabel("Three-month smoothed share (%)")
    axes[0,1].legend(fontsize=7, frameon=False)

    ts = theme_summary.sort_values("change_percentage_points")
    axes[1,0].barh(ts["theme"], ts["change_percentage_points"])
    axes[1,0].axvline(0, linewidth=0.8)
    axes[1,0].set_xlabel("Late minus early share (percentage points)")
    axes[1,0].tick_params(axis="y", labelsize=7)

    axes[1,1].plot(jsd["month"], jsd["jensen_shannon_divergence"])
    axes[1,1].fill_between(np.arange(len(jsd)), jsd["jensen_shannon_divergence"], alpha=0.2)
    axes[1,1].set_xticks(np.arange(0, len(jsd), max(1, len(jsd)//6)))
    axes[1,1].set_xticklabels(jsd["month"].iloc[::max(1, len(jsd)//6)], rotation=45, ha="right")
    axes[1,1].set_ylabel("Jensen-Shannon divergence")

    for ax in axes.ravel():
        ax.grid(True, alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIG / "figure_3_temporal_shifts.png", dpi=300)
    plt.close(fig)

    # Figure 4: source concentration
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    top = domains.head(12).iloc[::-1]
    axes[0].barh(top["domain"], top["share"] * 100)
    axes[0].set_xlabel("Share of records (%)")
    axes[0].tick_params(axis="y", labelsize=8)
    axes[1].plot(np.arange(1, len(domains)+1), domains["cumulative_share"] * 100)
    axes[1].set_xlabel("Number of ranked source domains")
    axes[1].set_ylabel("Cumulative share of records (%)")
    axes[1].grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "figure_4_source_concentration.png", dpi=300)
    plt.close(fig)

    print(f"Figures written to {FIG}")

if __name__ == "__main__":
    main()
