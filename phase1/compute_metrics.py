"""
Phase 1 - Compute the three key metrics from UCSD enrollment data.

Outputs:
  - data/enrollment_velocity_curve.csv   (enrollment velocity λ_t per section)
  - data/time_utility_index.json         (time-of-day desirability weights)
  - data/gridlock_baseline.json          (gridlock statistics)

The enrollment data spans the full quarter (~July to November for FA24).
We detect the enrollment window opening (first First-Pass enrollment spike)
and measure velocity from that point.
"""

import os
import json
import warnings
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
TERM = "FA24"


def load_schedule(term):
    """Load schedule and build course -> start_hour mapping."""
    path = os.path.join(DATA_DIR, f"schedule_{term}.tsv")
    df = pd.read_csv(path, sep="\t")
    records = []
    for _, row in df.iterrows():
        course = row["subj_course_id"]
        sec = row["sec_code"]
        meetings = str(row.get("meetings", ""))
        start_hour = _extract_start_hour(meetings)
        if start_hour is not None:
            records.append({
                "course": course,
                "section": sec,
                "start_hour": start_hour,
                "total_seats": row.get("total_seats", 0),
            })
    return pd.DataFrame(records)


def build_course_hour_map(schedule_df):
    """Build a course -> start_hour mapping (use first valid hour per course)."""
    hour_map = {}
    for _, row in schedule_df.iterrows():
        course = row["course"]
        if course not in hour_map:
            hour_map[course] = row["start_hour"]
    return hour_map


def get_all_section_csvs(term):
    """Get list of all section CSV files with parsed course/section info."""
    sec_dir = os.path.join(DATA_DIR, f"sections_{term}")
    if not os.path.exists(sec_dir):
        return []
    
    import re
    sections = []
    for fname in os.listdir(sec_dir):
        if not fname.endswith(".csv"):
            continue
        match = re.match(r"(.+)_([^.]+)\.csv", fname)
        if match:
            sections.append({
                "course": match.group(1),
                "section": match.group(2),
                "filename": fname,
            })
    return sections


def _extract_start_hour(meetings_str):
    if not meetings_str or meetings_str == "nan":
        return None
    for part in meetings_str.split("|"):
        fields = part.split(",")
        if len(fields) >= 3:
            time_range = fields[2].strip()
            if " - " in time_range:
                start_str = time_range.split(" - ")[0].strip()
                try:
                    h, m = start_str.split(":")
                    hour = int(h) + int(m) / 60.0
                    if 0 < hour < 24:
                        return hour
                except ValueError:
                    continue
    return None


def load_section_enrollment(term, course, section):
    """Load enrollment time series from CSV file."""
    sec_dir = os.path.join(DATA_DIR, f"sections_{term}")
    fname = f"{course}_{section}.csv"
    path = os.path.join(sec_dir, fname)
    return load_enrollment_csv(path)


def load_enrollment_csv(path):
    """Load enrollment data from a CSV file path."""
    if not os.path.exists(path):
        return None
    try:
        df = pd.read_csv(path)
        if "time" not in df.columns or "enrolled" not in df.columns:
            return None
        df["time"] = pd.to_datetime(df["time"])
        return df[["time", "enrolled", "available", "waitlisted", "total"]].copy()
    except Exception:
        return None


def detect_enrollment_start(edf):
    """Find the timestamp when enrollment first increases from 0 or jumps significantly."""
    if edf is None or len(edf) < 3:
        return None
    diffs = edf["enrolled"].diff().fillna(0)
    # Find first positive change
    pos = diffs[diffs > 0]
    if pos.empty:
        return None
    return edf.loc[pos.index[0], "time"]


# ---------------------------------------------------------------------------
# Metric 1: Enrollment Velocity
# ---------------------------------------------------------------------------

def exponential_model(t, lam, A):
    return A * (1.0 - np.exp(-lam * t))


def compute_enrollment_velocity(schedule_df, term):
    """Compute enrollment velocity (lambda) for all available section CSVs."""
    sec_dir = os.path.join(DATA_DIR, f"sections_{term}")
    sections = get_all_section_csvs(term)
    
    results = []
    for sec_info in sections:
        course, section = sec_info["course"], sec_info["section"]
        path = os.path.join(sec_dir, sec_info["filename"])
        edf = load_enrollment_csv(path)
        if edf is None or len(edf) < 10:
            continue

        total = edf["total"].iloc[0]
        if total <= 0 or total > 5000:
            continue

        # Detect enrollment start
        t_start = detect_enrollment_start(edf)
        if t_start is None:
            continue

        # Use data from enrollment start through +14 days (enrollment window)
        window = edf[(edf["time"] >= t_start) &
                      (edf["time"] <= t_start + pd.Timedelta(days=14))]
        if len(window) < 10:
            continue

        t_hours = (window["time"] - t_start).dt.total_seconds().values / 3600.0
        enrolled = window["enrolled"].values.astype(float)

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                popt, _ = curve_fit(
                    exponential_model, t_hours, enrolled,
                    p0=[0.01, total], bounds=([1e-6, 1], [5, total * 2]),
                    maxfev=5000
                )
            lam, A = popt
            predicted = exponential_model(t_hours, lam, A)
            ss_res = np.sum((enrolled - predicted) ** 2)
            ss_tot = np.sum((enrolled - enrolled.mean()) ** 2)
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0

            # Also compute "time to 90% fill" in hours
            if A > 0 and lam > 0:
                t90 = -np.log(1 - min(0.9, 0.9)) / lam
            else:
                t90 = np.nan

            results.append({
                "course": course,
                "section": section,
                "lambda": round(lam, 6),
                "A_asymptote": round(A, 1),
                "total_seats": int(total),
                "fill_pct_14d": round(enrolled[-1] / total, 3),
                "time_to_90pct_hours": round(t90, 1),
                "r_squared": round(r2, 4),
                "enrollment_start": str(t_start),
            })
        except (RuntimeError, ValueError):
            continue

    return pd.DataFrame(results)


# ---------------------------------------------------------------------------
# Metric 2: Time-of-Day Desirability Index
# ---------------------------------------------------------------------------

def compute_time_utility(schedule_df, term):
    """
    For each section, compute how quickly it fills (fill % at 48h mark).
    Then aggregate by start_hour to get a desirability index.
    Uses course-level hour mapping when exact section match isn't available.
    """
    sec_dir = os.path.join(DATA_DIR, f"sections_{term}")
    sections = get_all_section_csvs(term)
    course_hour_map = build_course_hour_map(schedule_df)
    
    records = []
    for sec_info in sections:
        course, section = sec_info["course"], sec_info["section"]
        
        # Look up start hour from schedule (first try exact match, then course-level)
        exact_match = schedule_df[(schedule_df["course"] == course) & 
                                   (schedule_df["section"] == section)]
        if not exact_match.empty:
            start_hour = exact_match.iloc[0]["start_hour"]
        elif course in course_hour_map:
            start_hour = course_hour_map[course]
        else:
            continue  # No hour info available
        
        path = os.path.join(sec_dir, sec_info["filename"])
        edf = load_enrollment_csv(path)
        if edf is None or len(edf) < 10:
            continue
        total = edf["total"].iloc[0]
        if total <= 0 or total > 5000:
            continue

        t_start = detect_enrollment_start(edf)
        if t_start is None:
            continue

        # Fill % at 48 hours after enrollment opens
        at_48h = edf[(edf["time"] >= t_start + pd.Timedelta(hours=47)) &
                      (edf["time"] <= t_start + pd.Timedelta(hours=49))]
        if at_48h.empty:
            # Use closest point after 48h
            after_48 = edf[edf["time"] >= t_start + pd.Timedelta(hours=48)]
            if after_48.empty:
                continue
            fill_48h = after_48["enrolled"].iloc[0] / total
        else:
            fill_48h = at_48h["enrolled"].iloc[0] / total

        records.append({
            "hour": round(start_hour),
            "fill_48h": min(fill_48h, 1.0),
            "course": course,
            "section": section,
        })

    if not records:
        return {str(h): 0.5 for h in range(7, 23)}

    df = pd.DataFrame(records)
    df["hour"] = df["hour"].astype(int).clip(7, 22)

    # Aggregate: median fill rate at 48h by hour
    hourly = df.groupby("hour").agg(
        median_fill=("fill_48h", "median"),
        n_sections=("fill_48h", "count"),
    ).reset_index()

    # Normalize to [0, 1]
    max_f = hourly["median_fill"].max()
    min_f = hourly["median_fill"].min()
    if max_f > min_f:
        hourly["utility"] = (hourly["median_fill"] - min_f) / (max_f - min_f)
    else:
        hourly["utility"] = 0.5

    result = {"_metadata": {"metric": "time_of_day_desirability", "term": term,
                            "method": "median_fill_pct_at_48h_normalized"}}
    for _, row in hourly.iterrows():
        result[str(int(row["hour"]))] = {
            "utility": round(row["utility"], 4),
            "median_fill_48h": round(row["median_fill"], 4),
            "n_sections": int(row["n_sections"]),
        }
    # Fill missing hours
    for h in range(7, 23):
        if str(h) not in result:
            result[str(h)] = {"utility": 0.0, "median_fill_48h": 0.0, "n_sections": 0}

    return result


# ---------------------------------------------------------------------------
# Metric 3: Gridlock Baseline
# ---------------------------------------------------------------------------

def compute_gridlock(schedule_df, term):
    """Compute gridlock baseline from all available section CSVs."""
    sec_dir = os.path.join(DATA_DIR, f"sections_{term}")
    sections = get_all_section_csvs(term)
    
    total_sections = 0
    full_w0 = 0
    gridlock_sections = 0
    details = []

    for sec_info in sections:
        course, section = sec_info["course"], sec_info["section"]
        path = os.path.join(sec_dir, sec_info["filename"])
        edf = load_enrollment_csv(path)
        if edf is None or len(edf) < 20:
            continue
        total = edf["total"].iloc[0]
        if total <= 0 or total > 5000:
            continue

        t_start = detect_enrollment_start(edf)
        if t_start is None:
            continue

        total_sections += 1

        # Week 0: first 14 days after enrollment opens
        week0 = edf[(edf["time"] >= t_start) &
                     (edf["time"] <= t_start + pd.Timedelta(days=14))]
        # Later: days 14-42 (weeks 2-6, covering quarter start + add/drop)
        later = edf[(edf["time"] > t_start + pd.Timedelta(days=14)) &
                     (edf["time"] <= t_start + pd.Timedelta(days=42))]

        if week0.empty:
            continue

        peak_enrolled_w0 = week0["enrolled"].max()
        peak_fill = peak_enrolled_w0 / total
        if peak_fill < 0.95:  # use 95% as "effectively full"
            continue
        full_w0 += 1

        if later.empty:
            continue
        enrolled_later = later["enrolled"].iloc[-1]
        # Drop rate as percentage of peak (not capacity) to handle over-enrollment
        drop_rate = (peak_enrolled_w0 - enrolled_later) / peak_enrolled_w0 if peak_enrolled_w0 > 0 else 0

        if drop_rate > 0.05:  # 5% drop threshold
            gridlock_sections += 1
            details.append({
                "course": course,
                "section": section,
                "peak_enrolled_w0": int(peak_enrolled_w0),
                "enrolled_later": int(enrolled_later),
                "total_seats": int(total),
                "drop_rate": round(drop_rate, 3),
            })

    gridlock_pct = gridlock_sections / total_sections * 100 if total_sections > 0 else 0

    return {
        "total_sections_analyzed": total_sections,
        "sections_full_at_w0": full_w0,
        "sections_full_w0_with_drops_w2": gridlock_sections,
        "gridlock_percentage": round(gridlock_pct, 2),
        "addressable_market_pct_of_full": round(
            gridlock_sections / full_w0 * 100 if full_w0 > 0 else 0, 2),
        "description": "Sections reaching >=95% capacity in first 14 days with >5% drop rate by Week 6",
        "top_gridlock_sections": sorted(details, key=lambda x: -x["drop_rate"])[:20],
    }


def main():
    print(f"Phase 1 Metrics Computation for {TERM}")
    print("=" * 60)

    print("\n1. Loading data...")
    schedule_df = load_schedule(TERM)
    sections = get_all_section_csvs(TERM)
    course_hour_map = build_course_hour_map(schedule_df)
    print(f"   Schedule: {len(schedule_df)} sections with parseable meeting times")
    print(f"   CSVs available: {len(sections)}")
    print(f"   Courses with hour mapping: {len(course_hour_map)}")

    print("\n2. Computing Enrollment Velocity (λ_t)...")
    velocity_df = compute_enrollment_velocity(schedule_df, TERM)
    out = os.path.join(DATA_DIR, "enrollment_velocity_curve.csv")
    velocity_df.to_csv(out, index=False)
    print(f"   Fitted {len(velocity_df)} sections → {out}")
    if not velocity_df.empty:
        print(f"   Median λ = {velocity_df['lambda'].median():.4f} hr⁻¹")
        print(f"   Median time to 90% = {velocity_df['time_to_90pct_hours'].median():.0f} hrs")
        print(f"   Median R² = {velocity_df['r_squared'].median():.3f}")

    print("\n3. Computing Time-of-Day Desirability Index...")
    time_util = compute_time_utility(schedule_df, TERM)
    out = os.path.join(DATA_DIR, "time_utility_index.json")
    with open(out, "w") as f:
        json.dump(time_util, f, indent=2, sort_keys=True)
    print(f"   Saved to {out}")
    print(f"   {'Hour':>6}  {'Utility':>8}  {'Fill@48h':>9}  {'N':>4}  Bar")
    for h in range(7, 23):
        entry = time_util.get(str(h), {})
        if isinstance(entry, dict) and "utility" in entry:
            u = entry["utility"]
            f48 = entry["median_fill_48h"]
            n = entry["n_sections"]
            bar = "█" * int(u * 30)
            print(f"   {h:>2}:00  {u:>8.3f}  {f48:>8.1%}  {n:>4}  {bar}")

    print("\n4. Computing Gridlock Baseline...")
    gridlock = compute_gridlock(schedule_df, TERM)
    out = os.path.join(DATA_DIR, "gridlock_baseline.json")
    with open(out, "w") as f:
        json.dump(gridlock, f, indent=2)
    print(f"   Saved to {out}")
    print(f"   Sections analyzed:       {gridlock['total_sections_analyzed']}")
    print(f"   Full at Week 0 (≥95%):   {gridlock['sections_full_at_w0']}")
    print(f"   With >5% drops by W6:    {gridlock['sections_full_w0_with_drops_w2']}")
    print(f"   Gridlock % (of total):   {gridlock['gridlock_percentage']}%")
    print(f"   Addressable mkt (of full): {gridlock['addressable_market_pct_of_full']}%")
    if gridlock["top_gridlock_sections"]:
        print(f"\n   Top gridlock sections:")
        for s in gridlock["top_gridlock_sections"][:5]:
            print(f"     {s['course']} {s['section']}: {s['drop_rate']:.0%} drop "
                  f"({s['peak_enrolled_w0']}/{s['total_seats']} → {s['enrolled_later']})")

    print("\n" + "=" * 60)
    print("Phase 1 complete.")


if __name__ == "__main__":
    main()
