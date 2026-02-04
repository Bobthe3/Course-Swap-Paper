"""
Waitlist Movement Analysis

Analyzes waitlist dynamics from Phase 1 enrollment data to understand:
1. Which courses have the highest waitlist activity (churn)
2. How waitlist behavior differs pre vs post course start date
3. The "psychological barrier" - do long waitlists deter enrollment?

Key insight: Students often won't join a waitlist of 20+ on a 100-person class
because being #21 feels hopeless, even if historical data shows high churn.
"""

import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "phase1", "data")
SECTIONS_DIR = os.path.join(DATA_DIR, "sections_FA24")

# FA24 key dates (approximate)
ENROLLMENT_START = pd.Timestamp("2024-08-12")  # First pass opens
QUARTER_START = pd.Timestamp("2024-09-26")  # Classes begin
ADD_DROP_END = pd.Timestamp("2024-10-11")  # End of Week 2


def load_section_data(filename):
    """Load a section CSV file."""
    path = os.path.join(SECTIONS_DIR, filename)
    try:
        df = pd.read_csv(path)
        df["time"] = pd.to_datetime(df["time"])
        return df
    except Exception:
        return None


def analyze_waitlist_movement(df, course, section):
    """
    Analyze waitlist movement for a single section.
    
    Returns dict with:
    - peak_waitlist: Maximum waitlist size
    - waitlist_churn: Total number of waitlist position changes
    - pre_start_churn: Churn before quarter starts
    - post_start_churn: Churn after quarter starts
    - clearance_rate: % of peak waitlist that eventually enrolled
    """
    if df is None or "waitlisted" not in df.columns:
        return None
    
    # Ensure sorted by time
    df = df.sort_values("time").copy()
    
    # Calculate waitlist changes
    df["waitlist_diff"] = df["waitlisted"].diff().fillna(0)
    df["enrolled_diff"] = df["enrolled"].diff().fillna(0)
    
    # Peak waitlist
    peak_waitlist = df["waitlisted"].max()
    if peak_waitlist == 0:
        return None
    
    # Total churn (sum of absolute changes)
    total_churn = df["waitlist_diff"].abs().sum()
    
    # Split by quarter start
    pre_start = df[df["time"] < QUARTER_START]
    post_start = df[df["time"] >= QUARTER_START]
    
    pre_churn = pre_start["waitlist_diff"].abs().sum() if len(pre_start) > 0 else 0
    post_churn = post_start["waitlist_diff"].abs().sum() if len(post_start) > 0 else 0
    
    # Waitlist additions and removals
    additions = df[df["waitlist_diff"] > 0]["waitlist_diff"].sum()
    removals = df[df["waitlist_diff"] < 0]["waitlist_diff"].abs().sum()
    
    # How many from waitlist got enrolled?
    # Estimate: enrollment increases when waitlist decreases (and class was full)
    capacity = df["total"].iloc[0]
    full_mask = df["enrolled"] >= capacity * 0.95
    
    waitlist_to_enrolled = 0
    for i in range(1, len(df)):
        if full_mask.iloc[i-1]:  # Was full
            enrolled_gain = max(0, df["enrolled"].iloc[i] - df["enrolled"].iloc[i-1])
            waitlist_drop = max(0, df["waitlisted"].iloc[i-1] - df["waitlisted"].iloc[i])
            # Waitlist conversion = min of the two
            waitlist_to_enrolled += min(enrolled_gain, waitlist_drop)
    
    clearance_rate = waitlist_to_enrolled / peak_waitlist if peak_waitlist > 0 else 0
    
    # Time spent at each waitlist size (for psychological barrier analysis)
    df["time_diff"] = df["time"].diff().dt.total_seconds() / 3600  # hours
    waitlist_hours = {}
    for ws in range(0, int(peak_waitlist) + 1, 5):  # Bucket by 5
        bucket = f"{ws}-{ws+4}"
        mask = (df["waitlisted"] >= ws) & (df["waitlisted"] < ws + 5)
        waitlist_hours[bucket] = df.loc[mask, "time_diff"].sum()
    
    return {
        "course": course,
        "section": section,
        "capacity": int(capacity),
        "peak_waitlist": int(peak_waitlist),
        "peak_waitlist_pct": round(peak_waitlist / capacity * 100, 1) if capacity > 0 else 0,
        "total_churn": int(total_churn),
        "pre_start_churn": int(pre_churn),
        "post_start_churn": int(post_churn),
        "additions": int(additions),
        "removals": int(removals),
        "waitlist_to_enrolled": int(waitlist_to_enrolled),
        "clearance_rate": round(clearance_rate * 100, 1),
        "waitlist_hours": waitlist_hours,
    }


def analyze_psychological_barrier(results):
    """
    Analyze if students avoid joining long waitlists.
    
    Hypothesis: Addition rate decreases as waitlist size increases,
    beyond what capacity constraints would explain.
    """
    # Group sections by peak waitlist size
    buckets = {
        "0-5": [],
        "6-10": [],
        "11-20": [],
        "21-50": [],
        "50+": [],
    }
    
    for r in results:
        peak = r["peak_waitlist"]
        cap = r["capacity"]
        if cap == 0:
            continue
        
        # Normalize additions by capacity
        normalized_additions = r["additions"] / cap
        
        if peak <= 5:
            buckets["0-5"].append(normalized_additions)
        elif peak <= 10:
            buckets["6-10"].append(normalized_additions)
        elif peak <= 20:
            buckets["11-20"].append(normalized_additions)
        elif peak <= 50:
            buckets["21-50"].append(normalized_additions)
        else:
            buckets["50+"].append(normalized_additions)
    
    analysis = {}
    for bucket, values in buckets.items():
        if values:
            analysis[bucket] = {
                "n_sections": len(values),
                "mean_normalized_additions": round(np.mean(values), 3),
                "median_normalized_additions": round(np.median(values), 3),
            }
    
    return analysis


def main():
    print("Waitlist Movement Analysis")
    print("=" * 60)
    
    # Get all section files
    section_files = [f for f in os.listdir(SECTIONS_DIR) if f.endswith(".csv")]
    print(f"Analyzing {len(section_files)} sections...")
    
    results = []
    for filename in section_files:
        # Parse course and section from filename
        parts = filename.replace(".csv", "").rsplit("_", 1)
        if len(parts) != 2:
            continue
        course, section = parts
        
        df = load_section_data(filename)
        if df is None:
            continue
        
        analysis = analyze_waitlist_movement(df, course, section)
        if analysis:
            results.append(analysis)
    
    print(f"Analyzed {len(results)} sections with waitlist activity")
    
    # Sort by total churn
    results.sort(key=lambda x: -x["total_churn"])
    
    # Top waitlist movement courses
    print("\n" + "=" * 60)
    print("TOP 20 COURSES BY WAITLIST MOVEMENT (CHURN)")
    print("=" * 60)
    print(f"{'Course':<20} {'Cap':>5} {'Peak WL':>8} {'Churn':>8} {'Pre':>6} {'Post':>6} {'Clear%':>7}")
    print("-" * 60)
    
    for r in results[:20]:
        print(f"{r['course']:<20} {r['capacity']:>5} {r['peak_waitlist']:>8} "
              f"{r['total_churn']:>8} {r['pre_start_churn']:>6} {r['post_start_churn']:>6} "
              f"{r['clearance_rate']:>6.1f}%")
    
    # Pre vs Post analysis
    print("\n" + "=" * 60)
    print("PRE-QUARTER VS POST-QUARTER WAITLIST DYNAMICS")
    print("=" * 60)
    
    total_pre = sum(r["pre_start_churn"] for r in results)
    total_post = sum(r["post_start_churn"] for r in results)
    
    print(f"Total pre-quarter churn:  {total_pre:,}")
    print(f"Total post-quarter churn: {total_post:,}")
    print(f"Ratio (pre/post):         {total_pre/total_post:.2f}x" if total_post > 0 else "N/A")
    
    # Courses with highest post-start activity (where TTC would help most)
    post_sorted = sorted(results, key=lambda x: -x["post_start_churn"])
    print("\nTop 10 courses with highest POST-START waitlist activity:")
    print("(These are prime candidates for TTC aftermarket)")
    for r in post_sorted[:10]:
        print(f"  {r['course']} {r['section']}: {r['post_start_churn']} changes, "
              f"clearance rate {r['clearance_rate']:.0f}%")
    
    # Psychological barrier analysis
    print("\n" + "=" * 60)
    print("PSYCHOLOGICAL BARRIER ANALYSIS")
    print("=" * 60)
    print("Do students avoid joining long waitlists?")
    print()
    
    barrier = analyze_psychological_barrier(results)
    print(f"{'Peak WL Bucket':<15} {'N Sections':>12} {'Mean Adds/Cap':>15} {'Median Adds/Cap':>15}")
    print("-" * 60)
    for bucket in ["0-5", "6-10", "11-20", "21-50", "50+"]:
        if bucket in barrier:
            b = barrier[bucket]
            print(f"{bucket:<15} {b['n_sections']:>12} {b['mean_normalized_additions']:>15.3f} "
                  f"{b['median_normalized_additions']:>15.3f}")
    
    print("\nInterpretation:")
    print("If mean_additions/capacity decreases as waitlist size increases,")
    print("it suggests students ARE avoiding long waitlists (psychological barrier).")
    
    # Save results
    output_dir = os.path.join(DATA_DIR, "analysis")
    os.makedirs(output_dir, exist_ok=True)
    
    output = {
        "summary": {
            "sections_analyzed": len(results),
            "total_pre_quarter_churn": total_pre,
            "total_post_quarter_churn": total_post,
        },
        "psychological_barrier": barrier,
        "top_churn_courses": results[:50],
    }
    
    path = os.path.join(output_dir, "waitlist_movement.json")
    with open(path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to: {path}")
    
    # Generate plot
    generate_plots(results, output_dir)


def generate_plots(results, output_dir):
    """Generate visualization of waitlist dynamics."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # 1. Pre vs Post churn distribution
    ax1 = axes[0, 0]
    pre_churns = [r["pre_start_churn"] for r in results if r["pre_start_churn"] > 0]
    post_churns = [r["post_start_churn"] for r in results if r["post_start_churn"] > 0]
    
    ax1.hist([pre_churns, post_churns], bins=30, label=["Pre-Quarter", "Post-Quarter"], alpha=0.7)
    ax1.set_xlabel("Waitlist Churn (# of changes)")
    ax1.set_ylabel("Number of Sections")
    ax1.set_title("Waitlist Churn: Pre vs Post Quarter Start")
    ax1.legend()
    ax1.set_xlim(0, 200)
    
    # 2. Peak waitlist vs clearance rate
    ax2 = axes[0, 1]
    peaks = [r["peak_waitlist"] for r in results]
    clearances = [r["clearance_rate"] for r in results]
    
    ax2.scatter(peaks, clearances, alpha=0.5, s=20)
    ax2.set_xlabel("Peak Waitlist Size")
    ax2.set_ylabel("Clearance Rate (%)")
    ax2.set_title("Waitlist Clearance Rate by Peak Size")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 150)
    
    # 3. Psychological barrier - additions by waitlist size
    ax3 = axes[1, 0]
    barrier_data = []
    for r in results:
        if r["capacity"] > 20:  # Only substantial classes
            barrier_data.append({
                "peak": r["peak_waitlist"],
                "adds_per_cap": r["additions"] / r["capacity"],
            })
    
    if barrier_data:
        df = pd.DataFrame(barrier_data)
        df["bucket"] = pd.cut(df["peak"], bins=[0, 5, 10, 20, 50, 200], 
                              labels=["1-5", "6-10", "11-20", "21-50", "50+"])
        bucket_means = df.groupby("bucket")["adds_per_cap"].mean()
        
        ax3.bar(range(len(bucket_means)), bucket_means.values, color="coral")
        ax3.set_xticks(range(len(bucket_means)))
        ax3.set_xticklabels(bucket_means.index)
        ax3.set_xlabel("Peak Waitlist Size")
        ax3.set_ylabel("Avg Additions / Capacity")
        ax3.set_title("Psychological Barrier: Do Long Waitlists Deter Joining?")
    
    # 4. Top courses bar chart
    ax4 = axes[1, 1]
    top_n = 15
    top_courses = [f"{r['course']}" for r in results[:top_n]]
    top_churns = [r["total_churn"] for r in results[:top_n]]
    
    y_pos = np.arange(len(top_courses))
    ax4.barh(y_pos, top_churns, color="steelblue")
    ax4.set_yticks(y_pos)
    ax4.set_yticklabels(top_courses, fontsize=8)
    ax4.invert_yaxis()
    ax4.set_xlabel("Total Waitlist Churn")
    ax4.set_title(f"Top {top_n} Courses by Waitlist Movement")
    
    plt.tight_layout()
    path = os.path.join(output_dir, "waitlist_movement.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"Plot saved to: {path}")


if __name__ == "__main__":
    main()
