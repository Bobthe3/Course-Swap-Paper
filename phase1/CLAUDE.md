# Course Swap – Phase 1: Data Acquisition & Metric Definition

## Project Context

This is Phase 1 of the Course Swap Dynamic Re-Optimization Module for UCSD. We are building a simulation that proves a Top Trading Cycles (TTC) algorithm can improve student welfare over the current Serial Dictatorship enrollment system.

Phase 1 computes three foundational metrics from real UCSD enrollment data that parameterize the simulation in Phase 2.

## Data Source

**UCSD-Historical-Enrollment-Data** GitHub organization: https://github.com/UCSD-Historical-Enrollment-Data

- Each term is its own repo (e.g., `2024Fall`, `2025Winter`)
- Repos are large (FA24 is ~6.7 GB) due to raw snapshots and plot images
- We only need `section/` (per-section enrollment time series) and the schedule TSV
- Schedule TSVs live in the main repo: `UCSDHistEnrollData/data/schedules/{TERM}.tsv`

### Data Format

**Schedule TSV** (`schedule_FA24.tsv`):
- Columns: `subj_course_id`, `sec_code`, `sec_id`, `instructor`, `total_seats`, `meetings`
- Meetings format: `LE,TuTh,10:00 - 11:20,BLDG RM|DI,W,14:00 - 14:50,BLDG RM`

**Section CSVs** (`section/CSE 100_A01.csv`):
- Columns: `time` (ISO 8601 Pacific), `enrolled`, `available`, `waitlisted`, `total`
- One file per course+section, ~7000 rows spanning the full quarter
- Enrollment window opens ~1 month before quarter start (e.g., late Aug for FA24)

## Data Acquisition Strategy

Due to git version constraints, we use the **GitHub API** to download section CSVs directly:

```bash
# Install dependencies
pip install -r requirements.txt

# Download all section data (uses Git Trees API for full file listing)
python download_data.py
```

The `download_data.py` script:
- Uses Git Trees API to get complete file listing (bypasses 1000-file limit)
- Downloads files in parallel (20 concurrent connections)
- Resumes interrupted downloads (skips existing files)

## Three Metrics to Compute

### 1. Enrollment Velocity (λ_t)
- **What**: Rate parameter of an exponential fill curve per section
- **How**: Detect enrollment window opening (first enrollment increase), fit `enrolled(t) = A * (1 - exp(-λt))` over the first 14 days
- **Output**: `data/enrollment_velocity_curve.csv`
- **Use in Phase 2**: Models the "Arrival Rate" in the Serial Dictatorship simulation (State 0)

### 2. Time-of-Day Desirability Index (U_time)
- **What**: Normalized weight [0.0, 1.0] for each hour of the day
- **How**: For each section, compute fill % at 48h after enrollment opens. Group by section start hour, take median fill rate, normalize to [0,1]
- **Output**: `data/time_utility_index.json`
- **Use in Phase 2**: The W_time component of agent utility function `U(s) = W_req + W_time + ε`

### 3. Gridlock Baseline
- **What**: % of sections that fill to ≥95% capacity early but then see significant drops
- **How**: Identify sections full within 14 days of enrollment opening, measure drop rate over next 4 weeks
- **Output**: `data/gridlock_baseline.json`
- **Use in Phase 2**: Quantifies the "addressable market" for TTC swaps

## File Structure

```
phase1/
├── CLAUDE.md              # This file
├── requirements.txt       # pandas, numpy, scipy, matplotlib, requests
├── download_data.py       # Data download (uses GitHub API with parallel downloads)
├── compute_metrics.py     # Main analysis: computes all 3 metrics
├── generate_plots.py      # Visualization script
└── data/
    ├── schedule_FA24.tsv              # Course schedule (8716 sections)
    ├── sections_FA24/                 # Section enrollment CSVs (3,263 files)
    ├── enrollment_velocity_curve.csv  # Output: metric 1 (1,288 sections)
    ├── time_utility_index.json        # Output: metric 2 (11 hours)
    ├── gridlock_baseline.json         # Output: metric 3
    └── plots/                         # Visualization outputs
        ├── enrollment_velocity_distribution.png
        ├── time_utility_bar_chart.png
        └── gridlock_summary.png
```

## Current Status

- [x] Schedule TSV downloaded and parsed (8716 total sections, 4044 with parseable meeting times)
- [x] `compute_metrics.py` written and tested on partial data (~300 sections)
- [x] Full section data downloaded (3,263 CSV files via GitHub API)
- [x] `compute_metrics.py` updated to process all available CSVs
- [x] Re-run `compute_metrics.py` on full data (1,288 sections analyzed)
- [x] Generate summary plots (enrollment velocity, time utility, gridlock)

### Results Summary (FA24)

**Enrollment Velocity (λ_t):**
- 1,288 sections fitted with exponential model
- Median λ = 0.0090 hr⁻¹ (976 sections with R² > 0.5)
- Median time to 90% fill = 255 hours (~10.6 days)
- Median R² = 0.796 (good fit quality)

**Time-of-Day Desirability Index:**
- 1,082 sections with hour assignments across 11 hours (8am-6pm)
- Peak desirability: 15:00 (3pm) with 28.6% fill at 48h
- Lowest desirability: 17:00 (5pm) with 8.8% fill at 48h
- Mid-morning (10-11am) and early afternoon (12pm) show moderate demand

**Gridlock Baseline:**
- 1,288 sections analyzed
- 548 (42.5%) reached ≥95% capacity in first 14 days
- 35 (2.7% of total, 6.4% of full) showed >5% drop rate by Week 6
- Top gridlock courses: PHYS 1C, PHYS 2B, CHEM 6B/6C, CSE 105, DSC 40A

## How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download section data (takes ~5 minutes)
python download_data.py

# 3. Run metrics computation
python compute_metrics.py

# 4. Generate plots
python generate_plots.py
```

## Next Steps: Phase 2

Phase 1 is complete. The outputs are ready for Phase 2:

1. **Build simulation engine** with synthetic student archetypes (N=10,000)
2. **Import Phase 1 metrics:**
   - `enrollment_velocity_curve.csv` → Agent arrival rate distribution
   - `time_utility_index.json` → W_time component of utility function
   - `gridlock_baseline.json` → Addressable market sizing
3. **Implement TTC algorithm** and compare against Serial Dictatorship baseline
4. **Test proximity restrictions** (δ = 1hr, 4hrs, 12hrs, 24hrs)

## Key Design Decisions

- Using FA24 as primary term (most recent complete Fall quarter with full data)
- Enrollment window detection: first positive `enrolled` diff in the time series
- Exponential fit window: 14 days from enrollment start (covers First + Second Pass)
- Time utility uses fill-at-48h rather than time-to-fill (more robust with sparse sampling)
- Gridlock threshold: ≥95% fill + >5% drop rate (relaxed from PRD's 100%/10% to capture more signal)
- Course-level hour mapping when exact section match unavailable (increases coverage)
