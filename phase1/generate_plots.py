"""
Generate summary plots for Phase 1 metrics.

Outputs:
  - data/plots/enrollment_velocity_distribution.png
  - data/plots/time_utility_bar_chart.png
  - data/plots/gridlock_summary.png
"""

import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
PLOTS_DIR = os.path.join(DATA_DIR, "plots")


def plot_velocity_distribution():
    """Plot distribution of enrollment velocity (lambda) values."""
    df = pd.read_csv(os.path.join(DATA_DIR, "enrollment_velocity_curve.csv"))
    
    # Filter out edge cases (lambda at bounds)
    df_valid = df[(df["lambda"] > 1e-5) & (df["lambda"] < 4.9) & (df["r_squared"] > 0.5)]
    
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    
    # 1. Lambda distribution
    ax1 = axes[0]
    ax1.hist(df_valid["lambda"], bins=50, edgecolor="black", alpha=0.7, color="steelblue")
    ax1.axvline(df_valid["lambda"].median(), color="red", linestyle="--", 
                label=f'Median: {df_valid["lambda"].median():.4f}')
    ax1.set_xlabel("Enrollment Rate (λ, hr⁻¹)")
    ax1.set_ylabel("Number of Sections")
    ax1.set_title("Distribution of Enrollment Velocity")
    ax1.legend()
    ax1.set_xlim(0, 0.3)
    
    # 2. Time to 90% fill
    ax2 = axes[1]
    t90_valid = df_valid[df_valid["time_to_90pct_hours"] < 1000]["time_to_90pct_hours"]
    ax2.hist(t90_valid, bins=50, edgecolor="black", alpha=0.7, color="coral")
    ax2.axvline(t90_valid.median(), color="red", linestyle="--",
                label=f'Median: {t90_valid.median():.0f} hrs')
    ax2.set_xlabel("Time to 90% Fill (hours)")
    ax2.set_ylabel("Number of Sections")
    ax2.set_title("Time to 90% Capacity")
    ax2.legend()
    
    # 3. R² distribution
    ax3 = axes[2]
    ax3.hist(df_valid["r_squared"], bins=30, edgecolor="black", alpha=0.7, color="seagreen")
    ax3.axvline(df_valid["r_squared"].median(), color="red", linestyle="--",
                label=f'Median: {df_valid["r_squared"].median():.3f}')
    ax3.set_xlabel("R² (Goodness of Fit)")
    ax3.set_ylabel("Number of Sections")
    ax3.set_title("Exponential Fit Quality")
    ax3.legend()
    
    plt.tight_layout()
    out_path = os.path.join(PLOTS_DIR, "enrollment_velocity_distribution.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")
    
    return df_valid


def plot_time_utility():
    """Plot time-of-day desirability index."""
    with open(os.path.join(DATA_DIR, "time_utility_index.json")) as f:
        data = json.load(f)
    
    hours = list(range(7, 23))
    utilities = []
    fill_rates = []
    n_sections = []
    
    for h in hours:
        entry = data.get(str(h), {})
        utilities.append(entry.get("utility", 0))
        fill_rates.append(entry.get("median_fill_48h", 0))
        n_sections.append(entry.get("n_sections", 0))
    
    fig, ax1 = plt.subplots(figsize=(12, 5))
    
    # Bar chart for utility
    bars = ax1.bar(hours, utilities, color="steelblue", alpha=0.8, label="Utility Index")
    ax1.set_xlabel("Hour of Day")
    ax1.set_ylabel("Utility Index (0-1)", color="steelblue")
    ax1.tick_params(axis="y", labelcolor="steelblue")
    ax1.set_ylim(0, 1.1)
    ax1.set_xticks(hours)
    ax1.set_xticklabels([f"{h}:00" for h in hours], rotation=45, ha="right")
    
    # Secondary axis for fill rate
    ax2 = ax1.twinx()
    ax2.plot(hours, [f * 100 for f in fill_rates], "o-", color="coral", 
             linewidth=2, markersize=6, label="Fill Rate @ 48h")
    ax2.set_ylabel("Fill Rate at 48h (%)", color="coral")
    ax2.tick_params(axis="y", labelcolor="coral")
    ax2.set_ylim(0, 35)
    
    # Add section counts as text
    for h, n, u in zip(hours, n_sections, utilities):
        if n > 0:
            ax1.text(h, u + 0.03, f"n={n}", ha="center", va="bottom", fontsize=7)
    
    ax1.set_title("Time-of-Day Desirability Index (FA24)\nHigher = More Desirable (fills faster at 48h)")
    fig.legend(loc="upper right", bbox_to_anchor=(0.88, 0.88))
    
    plt.tight_layout()
    out_path = os.path.join(PLOTS_DIR, "time_utility_bar_chart.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")


def plot_gridlock_summary():
    """Plot gridlock baseline statistics."""
    with open(os.path.join(DATA_DIR, "gridlock_baseline.json")) as f:
        data = json.load(f)
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # 1. Pie chart of section categories
    ax1 = axes[0]
    total = data["total_sections_analyzed"]
    full = data["sections_full_at_w0"]
    gridlock = data["sections_full_w0_with_drops_w2"]
    
    sizes = [total - full, full - gridlock, gridlock]
    labels = [f"Not Full (<95%)\n{total - full} sections",
              f"Full, Stable\n{full - gridlock} sections", 
              f"Gridlock\n{gridlock} sections"]
    colors = ["lightgray", "steelblue", "coral"]
    explode = (0, 0, 0.1)
    
    ax1.pie(sizes, labels=labels, colors=colors, explode=explode,
            autopct=lambda p: f'{p:.1f}%' if p > 2 else '',
            startangle=90)
    ax1.set_title(f"Section Classification (N={total})")
    
    # 2. Top gridlock sections bar chart
    ax2 = axes[1]
    top_sections = data["top_gridlock_sections"][:10]
    if top_sections:
        names = [f"{s['course']} {s['section']}" for s in top_sections]
        drop_rates = [s["drop_rate"] * 100 for s in top_sections]
        
        y_pos = np.arange(len(names))
        ax2.barh(y_pos, drop_rates, color="coral", alpha=0.8)
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(names)
        ax2.invert_yaxis()
        ax2.set_xlabel("Drop Rate (%)")
        ax2.set_title("Top Gridlock Sections\n(High initial fill, high drop rate)")
        
        for i, (rate, s) in enumerate(zip(drop_rates, top_sections)):
            ax2.text(rate + 1, i, f"{s['peak_enrolled_w0']}→{s['enrolled_later']}", 
                     va="center", fontsize=8)
    
    plt.tight_layout()
    out_path = os.path.join(PLOTS_DIR, "gridlock_summary.png")
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")


def main():
    os.makedirs(PLOTS_DIR, exist_ok=True)
    print("Generating Phase 1 Summary Plots")
    print("=" * 50)
    
    print("\n1. Enrollment Velocity Distribution...")
    velocity_df = plot_velocity_distribution()
    print(f"   Valid sections (R² > 0.5): {len(velocity_df)}")
    
    print("\n2. Time-of-Day Utility Index...")
    plot_time_utility()
    
    print("\n3. Gridlock Summary...")
    plot_gridlock_summary()
    
    print("\n" + "=" * 50)
    print(f"All plots saved to: {PLOTS_DIR}")


if __name__ == "__main__":
    main()
