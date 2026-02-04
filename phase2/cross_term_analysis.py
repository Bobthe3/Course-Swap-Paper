"""
Cross-Term Analysis Script.

Computes enrollment metrics and runs simulations across multiple terms
to validate that TTC findings are consistent across different quarters.
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from scipy.optimize import curve_fit
from collections import Counter, defaultdict
import re

# Paths
PHASE1_DATA = os.path.join(os.path.dirname(__file__), "..", "phase1", "data")
TERMS = ["FA24", "WI24", "SP24", "WI25"]


def exponential_fill(t, A, lamb):
    """Exponential fill model: enrolled(t) = A * (1 - exp(-λt))"""
    return A * (1 - np.exp(-lamb * t))


def compute_metrics_for_term(term: str) -> dict:
    """Compute enrollment velocity and waitlist metrics for a term."""
    section_dir = os.path.join(PHASE1_DATA, f"sections_{term}")
    schedule_path = os.path.join(PHASE1_DATA, f"schedule_{term}.tsv")
    
    if not os.path.exists(section_dir):
        print(f"  Warning: No section data for {term}")
        return None
    
    # Load schedule for capacity info
    schedule_df = None
    if os.path.exists(schedule_path):
        schedule_df = pd.read_csv(schedule_path, sep='\t')
        schedule_df['section_key'] = schedule_df['subj_course_id'] + '_' + schedule_df['sec_code']
    
    # Parse start times from schedule
    schedule_times = {}
    if schedule_df is not None:
        for _, row in schedule_df.iterrows():
            meetings = row.get('meetings', '')
            if pd.isna(meetings):
                continue
            # Parse time from meetings string
            match = re.search(r'(\d{1,2}):(\d{2})\s*-\s*\d{1,2}:\d{2}', meetings)
            if match and 'N/A' not in meetings and '0:00 - 0:00' not in meetings:
                hour = int(match.group(1))
                if 7 <= hour <= 22:
                    key = f"{row['subj_course_id']}_{row['sec_code']}"
                    schedule_times[key] = hour
    
    # Collect section files
    section_files = [f for f in os.listdir(section_dir) if f.endswith('.csv')]
    print(f"  Processing {len(section_files)} sections for {term}...")
    
    results = {
        'term': term,
        'n_sections': len(section_files),
        'velocity': [],
        'total_churn': 0,
        'pre_start_churn': 0,
        'post_start_churn': 0,
        'start_hour_dist': Counter(),
        'peak_waitlist_sections': 0,
        'gridlock_sections': 0,
    }
    
    processed = 0
    for fname in section_files:
        try:
            df = pd.read_csv(os.path.join(section_dir, fname))
            if len(df) < 10:
                continue
            
            # Parse course/section from filename
            parts = fname.replace('.csv', '').rsplit('_', 1)
            if len(parts) != 2:
                continue
            course, section = parts
            section_key = f"{course}_{section}"
            
            # Get capacity from schedule
            capacity = 0
            if schedule_df is not None:
                matches = schedule_df[schedule_df['section_key'] == section_key]
                if len(matches) > 0:
                    capacity = matches.iloc[0].get('total_seats', 0)
                    if pd.isna(capacity):
                        capacity = 0
            
            if capacity <= 0:
                # Estimate from max enrollment
                capacity = max(df['enrolled'].max(), df.get('total', df['enrolled']).max())
            
            # Track start hour
            if section_key in schedule_times:
                results['start_hour_dist'][schedule_times[section_key]] += 1
            
            # Calculate churn (waitlist movement)
            if 'waitlisted' in df.columns:
                waitlist_changes = df['waitlisted'].diff().abs().sum()
                results['total_churn'] += waitlist_changes
                
                if df['waitlisted'].max() > 5:
                    results['peak_waitlist_sections'] += 1
            
            # Fit enrollment velocity
            df['time'] = pd.to_datetime(df['time'])
            df = df.sort_values('time')
            
            # Find enrollment start (first increase)
            diffs = df['enrolled'].diff()
            start_idx = diffs[diffs > 0].index.min()
            if pd.isna(start_idx):
                continue
            
            df_fit = df.loc[start_idx:].copy()
            if len(df_fit) < 10:
                continue
            
            # Convert to hours from start
            t0 = df_fit['time'].iloc[0]
            df_fit['hours'] = (df_fit['time'] - t0).dt.total_seconds() / 3600
            
            # Only fit first 14 days
            df_fit = df_fit[df_fit['hours'] <= 336]
            if len(df_fit) < 10:
                continue
            
            # Fit exponential
            try:
                popt, _ = curve_fit(
                    exponential_fill,
                    df_fit['hours'].values,
                    df_fit['enrolled'].values,
                    p0=[capacity, 0.01],
                    bounds=([0, 1e-6], [capacity * 2, 5]),
                    maxfev=5000
                )
                A, lamb = popt
                
                # Calculate R²
                y_pred = exponential_fill(df_fit['hours'].values, A, lamb)
                ss_res = np.sum((df_fit['enrolled'].values - y_pred) ** 2)
                ss_tot = np.sum((df_fit['enrolled'].values - df_fit['enrolled'].mean()) ** 2)
                r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                
                if r_squared > 0.3:  # Reasonable fit
                    results['velocity'].append({
                        'course': course,
                        'section': section,
                        'lambda': lamb,
                        'r_squared': r_squared,
                        'capacity': capacity,
                    })
                
                # Check for gridlock (fills fast then drops)
                if capacity > 0:
                    max_fill = df['enrolled'].max() / capacity
                    final_fill = df['enrolled'].iloc[-1] / capacity
                    if max_fill >= 0.95 and (max_fill - final_fill) > 0.05:
                        results['gridlock_sections'] += 1
                
            except Exception:
                pass
            
            processed += 1
            
        except Exception as e:
            continue
    
    print(f"    Processed {processed} sections, {len(results['velocity'])} velocity fits")
    
    # Compute summary statistics
    if results['velocity']:
        lambdas = [v['lambda'] for v in results['velocity']]
        results['median_lambda'] = np.median(lambdas)
        results['mean_lambda'] = np.mean(lambdas)
        results['time_to_90pct_hours'] = np.log(10) / results['median_lambda'] if results['median_lambda'] > 0 else None
    
    return results


def compare_terms():
    """Compare metrics across all terms."""
    print("=" * 80)
    print("CROSS-TERM ANALYSIS")
    print("=" * 80)
    
    all_results = {}
    
    for term in TERMS:
        print(f"\n[{term}]")
        metrics = compute_metrics_for_term(term)
        if metrics:
            all_results[term] = metrics
    
    # Print comparison table
    print("\n" + "=" * 80)
    print("SUMMARY COMPARISON")
    print("=" * 80)
    
    print(f"\n{'Term':<8} {'Sections':<10} {'Velocity Fits':<15} {'Median λ':<12} {'Time to 90%':<15} {'Gridlock':<10}")
    print("-" * 80)
    
    for term, data in all_results.items():
        n_fits = len(data.get('velocity', []))
        median_l = data.get('median_lambda', 0)
        t90 = data.get('time_to_90pct_hours', 0)
        gridlock = data.get('gridlock_sections', 0)
        
        t90_str = f"{t90:.1f}h ({t90/24:.1f}d)" if t90 else "N/A"
        
        print(f"{term:<8} {data['n_sections']:<10} {n_fits:<15} {median_l:.4f}      {t90_str:<15} {gridlock:<10}")
    
    # Start hour distribution comparison
    print("\n" + "-" * 80)
    print("START HOUR DISTRIBUTION BY TERM")
    print("-" * 80)
    
    all_hours = set()
    for data in all_results.values():
        all_hours.update(data.get('start_hour_dist', {}).keys())
    
    print(f"\n{'Hour':<6}", end="")
    for term in TERMS:
        if term in all_results:
            print(f"{term:<10}", end="")
    print()
    print("-" * 50)
    
    for hour in sorted(all_hours):
        print(f"{hour:02d}:00 ", end="")
        for term in TERMS:
            if term in all_results:
                count = all_results[term].get('start_hour_dist', {}).get(hour, 0)
                total = sum(all_results[term].get('start_hour_dist', {}).values())
                pct = count / total * 100 if total > 0 else 0
                print(f"{pct:6.1f}%   ", end="")
        print()
    
    # Key findings
    print("\n" + "=" * 80)
    print("KEY FINDINGS")
    print("=" * 80)
    
    # Check consistency
    lambdas = [all_results[t].get('median_lambda', 0) for t in TERMS if t in all_results]
    if len(lambdas) >= 2:
        cv = np.std(lambdas) / np.mean(lambdas) * 100
        print(f"\n1. Enrollment velocity consistency across terms:")
        print(f"   - Median λ values: {[f'{l:.4f}' for l in lambdas]}")
        print(f"   - Coefficient of variation: {cv:.1f}%")
        print(f"   - {'GOOD' if cv < 30 else 'VARIABLE'}: {'Consistent' if cv < 30 else 'High variation'} across terms")
    
    gridlocks = [all_results[t].get('gridlock_sections', 0) for t in TERMS if t in all_results]
    print(f"\n2. Gridlock sections by term: {gridlocks}")
    print(f"   - Average: {np.mean(gridlocks):.1f} sections per term show fill-then-drop pattern")
    
    # Save results
    output_dir = os.path.join(os.path.dirname(__file__), "data", "validation")
    os.makedirs(output_dir, exist_ok=True)
    
    # Convert Counter objects to dicts for JSON serialization
    for term, data in all_results.items():
        if 'start_hour_dist' in data:
            data['start_hour_dist'] = dict(data['start_hour_dist'])
    
    with open(os.path.join(output_dir, "cross_term_analysis.json"), "w") as f:
        json.dump(all_results, f, indent=2, default=lambda x: float(x) if isinstance(x, (np.integer, np.floating)) else x)
    
    print(f"\nResults saved to: {output_dir}/cross_term_analysis.json")
    
    return all_results


if __name__ == "__main__":
    compare_terms()
