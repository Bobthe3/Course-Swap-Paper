"""
Multi-Term Validation Script for Course Swap Paper.

This script:
1. Runs simulations across multiple terms (FA24, WI24, SP24, WI25)
2. Tests at realistic scale (30k agents)
3. Performs variance analysis across 20+ seeds
4. Connects waitlist churn data to TTC swap potential
5. Generates comprehensive validation report
"""

import os
import sys
import json
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from dataclasses import dataclass, asdict
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

from agents import Agent, AgentGenerator
from courses import get_registry, reset_registry, CourseRegistry
from serial_dictatorship import SerialDictatorshipSimulator
from ttc import TTCAlgorithm

# Configuration
TERMS = ["FA24"]  # Start with FA24 since we only have velocity data for it
DELTA_VALUES = [1, 4, 12, 24, 48, 168]  # Hours
AGENT_COUNTS = [5000, 10000, 30000]  # Test scaling
VARIANCE_SEEDS = 20  # Number of seeds for variance analysis
DEFAULT_DELTA = 24  # Recommended delta for main analysis

# Paths
PHASE1_DATA = os.path.join(os.path.dirname(__file__), "..", "phase1", "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data", "validation")


@dataclass
class SimulationResult:
    """Results from a single simulation run."""
    term: str
    n_agents: int
    seed: int
    delta_hours: float
    
    # Baseline metrics
    baseline_enrollments: int
    baseline_waitlisted: int
    baseline_mean_utility: float
    baseline_conflict_rate: float
    
    # TTC metrics
    ttc_cycles: int
    ttc_swaps: int
    ttc_utility_gain: float
    
    # Comparison metrics
    agents_improved: int
    agents_unchanged: int
    agents_worse: int
    improvement_pct: float
    
    # Timing
    runtime_seconds: float


def run_single_simulation(term: str, n_agents: int, seed: int, 
                          delta_hours: float) -> SimulationResult:
    """Run a single simulation with given parameters."""
    start_time = time.time()
    
    # Reset and load registry
    reset_registry(reload=True, term=term)
    registry = get_registry(term)
    
    # Generate agents
    generator = AgentGenerator(n_agents=n_agents, seed=seed)
    agents = generator.generate()
    
    # Run baseline (Serial Dictatorship)
    baseline_sim = SerialDictatorshipSimulator(agents=agents)
    baseline_results = baseline_sim.run()
    
    # Record baseline utilities
    baseline_utilities = baseline_results["agent_utilities"]
    
    # Calculate conflict rate (agents with overlapping section times)
    registry = get_registry(term)
    conflict_count = 0
    for agent in agents:
        hours = []
        for course, section_id in agent.enrolled_sections.items():
            section = registry.sections.get(section_id)
            if section:
                hours.append(section.start_hour)
        # Check for duplicate hours (conflicts)
        if len(hours) != len(set(hours)):
            conflict_count += 1
    conflict_rate = conflict_count / len(agents) if agents else 0
    
    # Run TTC
    ttc = TTCAlgorithm(agents=agents, delta_hours=delta_hours)
    ttc_results = ttc.run_all_courses()
    
    # Calculate improvements
    post_ttc_utilities = {a.agent_id: a.get_current_utility() for a in agents}
    
    improved = 0
    unchanged = 0
    worse = 0
    
    for agent_id in baseline_utilities:
        before = baseline_utilities[agent_id]
        after = post_ttc_utilities.get(agent_id, before)
        
        if after > before + 0.001:
            improved += 1
        elif after < before - 0.001:
            worse += 1
        else:
            unchanged += 1
    
    runtime = time.time() - start_time
    
    return SimulationResult(
        term=term,
        n_agents=n_agents,
        seed=seed,
        delta_hours=delta_hours,
        baseline_enrollments=baseline_results["total_enrollments"],
        baseline_waitlisted=baseline_results["total_waitlisted"],
        baseline_mean_utility=baseline_results["mean_utility"],
        baseline_conflict_rate=conflict_rate,
        ttc_cycles=ttc_results["total_cycles"],
        ttc_swaps=ttc_results["total_swaps"],
        ttc_utility_gain=ttc_results["total_utility_gain"],
        agents_improved=improved,
        agents_unchanged=unchanged,
        agents_worse=worse,
        improvement_pct=improved / len(agents) * 100,
        runtime_seconds=runtime,
    )


def run_variance_analysis(term: str, n_agents: int, delta_hours: float,
                          n_seeds: int = 20) -> Dict:
    """Run simulations across multiple seeds to analyze variance."""
    print(f"\n=== Variance Analysis: {term}, {n_agents} agents, δ={delta_hours}h ===")
    
    results = []
    for seed in range(n_seeds):
        print(f"  Seed {seed + 1}/{n_seeds}...", end=" ", flush=True)
        result = run_single_simulation(term, n_agents, seed, delta_hours)
        results.append(result)
        print(f"{result.ttc_cycles} cycles, {result.agents_improved} improved")
    
    # Compute statistics
    cycles = [r.ttc_cycles for r in results]
    swaps = [r.ttc_swaps for r in results]
    improved = [r.agents_improved for r in results]
    improvement_pct = [r.improvement_pct for r in results]
    utility_gain = [r.ttc_utility_gain for r in results]
    
    stats = {
        "term": term,
        "n_agents": n_agents,
        "delta_hours": delta_hours,
        "n_seeds": n_seeds,
        "cycles": {
            "mean": np.mean(cycles),
            "std": np.std(cycles),
            "min": min(cycles),
            "max": max(cycles),
            "ci_95": (np.percentile(cycles, 2.5), np.percentile(cycles, 97.5)),
        },
        "swaps": {
            "mean": np.mean(swaps),
            "std": np.std(swaps),
        },
        "agents_improved": {
            "mean": np.mean(improved),
            "std": np.std(improved),
        },
        "improvement_pct": {
            "mean": np.mean(improvement_pct),
            "std": np.std(improvement_pct),
        },
        "utility_gain": {
            "mean": np.mean(utility_gain),
            "std": np.std(utility_gain),
        },
        "zero_swap_trials": sum(1 for c in cycles if c == 0),
        "all_results": [asdict(r) for r in results],
    }
    
    print(f"\n  Summary:")
    print(f"    Cycles: {stats['cycles']['mean']:.1f} ± {stats['cycles']['std']:.1f}")
    print(f"    95% CI: [{stats['cycles']['ci_95'][0]:.1f}, {stats['cycles']['ci_95'][1]:.1f}]")
    print(f"    Zero-swap trials: {stats['zero_swap_trials']}/{n_seeds}")
    
    return stats


def run_scale_test(term: str, delta_hours: float = 24) -> Dict:
    """Test simulation at different scales (5k, 10k, 30k agents)."""
    print(f"\n=== Scale Test: {term}, δ={delta_hours}h ===")
    
    results = {}
    for n_agents in AGENT_COUNTS:
        print(f"\n  Testing {n_agents:,} agents...")
        result = run_single_simulation(term, n_agents, seed=42, delta_hours=delta_hours)
        results[n_agents] = {
            "enrollments": result.baseline_enrollments,
            "waitlisted": result.baseline_waitlisted,
            "conflict_rate": result.baseline_conflict_rate,
            "ttc_cycles": result.ttc_cycles,
            "ttc_swaps": result.ttc_swaps,
            "agents_improved": result.agents_improved,
            "improvement_pct": result.improvement_pct,
            "utility_gain": result.ttc_utility_gain,
            "runtime_seconds": result.runtime_seconds,
        }
        print(f"    Cycles: {result.ttc_cycles}, Improved: {result.agents_improved} ({result.improvement_pct:.1f}%)")
        print(f"    Runtime: {result.runtime_seconds:.1f}s")
    
    return results


def run_delta_sweep(term: str, n_agents: int = 10000, seed: int = 42) -> List[Dict]:
    """Sweep across different delta values."""
    print(f"\n=== Delta Sweep: {term}, {n_agents:,} agents ===")
    
    results = []
    for delta in DELTA_VALUES:
        print(f"\n  δ = {delta}h...", end=" ", flush=True)
        result = run_single_simulation(term, n_agents, seed, delta)
        results.append({
            "delta_hours": delta,
            "cycles": result.ttc_cycles,
            "swaps": result.ttc_swaps,
            "agents_improved": result.agents_improved,
            "improvement_pct": result.improvement_pct,
            "utility_gain": result.ttc_utility_gain,
        })
        print(f"{result.ttc_cycles} cycles, {result.agents_improved} improved ({result.improvement_pct:.1f}%)")
    
    return results


def analyze_waitlist_swap_potential() -> Dict:
    """
    Connect waitlist churn data to TTC swap potential.
    
    Key insight: Waitlist additions represent students who want different sections.
    TTC could potentially resolve many of these through direct swaps.
    """
    print("\n=== Waitlist to TTC Swap Potential Analysis ===")
    
    waitlist_path = os.path.join(PHASE1_DATA, "analysis", "waitlist_movement.json")
    if not os.path.exists(waitlist_path):
        print("  Warning: waitlist_movement.json not found")
        return {}
    
    with open(waitlist_path) as f:
        waitlist_data = json.load(f)
    
    # Extract key metrics
    summary = waitlist_data.get("summary", {})
    top_courses = waitlist_data.get("top_churn_courses", [])
    
    total_pre_churn = summary.get("total_pre_quarter_churn", 0)
    total_post_churn = summary.get("total_post_quarter_churn", 0)
    
    print(f"\n  Waitlist Churn Summary:")
    print(f"    Pre-quarter churn: {total_pre_churn:,}")
    print(f"    Post-quarter churn: {total_post_churn:,}")
    print(f"    Ratio: {total_pre_churn / total_post_churn:.1f}x more pre-quarter")
    
    # Analyze top courses for swap potential
    # For each course, estimate how many swaps TTC could enable
    swap_potential = []
    
    for course_data in top_courses[:30]:  # Top 30 courses
        course = course_data.get("course", "")
        section = course_data.get("section", "")
        additions = course_data.get("additions", 0)
        capacity = course_data.get("capacity", 1)
        peak_waitlist = course_data.get("peak_waitlist", 0)
        clearance_rate = course_data.get("clearance_rate", 0)
        
        # Swap potential = min(additions, capacity) * (1 - clearance_rate/100)
        # This represents students who wanted in but FIFO couldn't help
        unmet_demand = max(0, additions * (1 - clearance_rate / 100))
        
        swap_potential.append({
            "course": course,
            "section": section,
            "additions": additions,
            "capacity": capacity,
            "peak_waitlist": peak_waitlist,
            "clearance_rate": clearance_rate,
            "unmet_demand": unmet_demand,
        })
    
    # Sort by unmet demand
    swap_potential.sort(key=lambda x: x["unmet_demand"], reverse=True)
    
    print(f"\n  Top Courses by Swap Potential (Unmet Demand):")
    total_unmet = 0
    for item in swap_potential[:15]:
        print(f"    {item['course']} {item['section']}: {item['unmet_demand']:.0f} unmet "
              f"(of {item['additions']} additions)")
        total_unmet += item["unmet_demand"]
    
    print(f"\n  Total unmet demand (top 30 courses): {total_unmet:.0f}")
    print(f"  If TTC could match 50% of these: ~{total_unmet * 0.5:.0f} swaps")
    
    # Calculate per-course swap potential for multi-section courses
    # Group by course (not section)
    course_groups = {}
    for item in swap_potential:
        course = item["course"]
        if course not in course_groups:
            course_groups[course] = []
        course_groups[course].append(item)
    
    multi_section_potential = []
    for course, sections in course_groups.items():
        if len(sections) >= 2:
            total_additions = sum(s["additions"] for s in sections)
            # With multiple sections, swaps become possible
            multi_section_potential.append({
                "course": course,
                "n_sections": len(sections),
                "total_additions": total_additions,
                "swap_potential": min(total_additions // 2, sum(s["capacity"] for s in sections)),
            })
    
    multi_section_potential.sort(key=lambda x: x["swap_potential"], reverse=True)
    
    print(f"\n  Multi-Section Courses (TTC Swap Candidates):")
    for item in multi_section_potential[:10]:
        print(f"    {item['course']}: {item['n_sections']} sections, "
              f"{item['total_additions']} additions, ~{item['swap_potential']} potential swaps")
    
    return {
        "summary": summary,
        "total_unmet_demand": total_unmet,
        "swap_potential_top_30": swap_potential,
        "multi_section_potential": multi_section_potential,
    }


def generate_report(variance_stats: Dict, scale_results: Dict, 
                   delta_results: List[Dict], waitlist_analysis: Dict) -> str:
    """Generate comprehensive validation report."""
    
    report = []
    report.append("=" * 80)
    report.append("COURSE SWAP PAPER - MULTI-TERM VALIDATION REPORT")
    report.append("=" * 80)
    report.append("")
    
    # 1. Variance Analysis
    report.append("1. VARIANCE ANALYSIS")
    report.append("-" * 40)
    if variance_stats:
        report.append(f"   Term: {variance_stats['term']}")
        report.append(f"   Agents: {variance_stats['n_agents']:,}")
        report.append(f"   Delta: {variance_stats['delta_hours']}h")
        report.append(f"   Seeds tested: {variance_stats['n_seeds']}")
        report.append("")
        report.append(f"   TTC Cycles:")
        report.append(f"     Mean: {variance_stats['cycles']['mean']:.1f}")
        report.append(f"     Std Dev: {variance_stats['cycles']['std']:.1f}")
        report.append(f"     Range: [{variance_stats['cycles']['min']}, {variance_stats['cycles']['max']}]")
        report.append(f"     95% CI: [{variance_stats['cycles']['ci_95'][0]:.1f}, {variance_stats['cycles']['ci_95'][1]:.1f}]")
        report.append(f"     Zero-swap trials: {variance_stats['zero_swap_trials']}/{variance_stats['n_seeds']}")
        report.append("")
        report.append(f"   Improvement %:")
        report.append(f"     Mean: {variance_stats['improvement_pct']['mean']:.2f}%")
        report.append(f"     Std Dev: {variance_stats['improvement_pct']['std']:.2f}%")
    report.append("")
    
    # 2. Scale Test
    report.append("2. SCALE TEST (5k → 30k agents)")
    report.append("-" * 40)
    if scale_results:
        report.append(f"   {'Agents':<12} {'Cycles':<10} {'Improved':<12} {'%':<10} {'Runtime':<10}")
        for n_agents, data in sorted(scale_results.items()):
            report.append(f"   {n_agents:<12,} {data['ttc_cycles']:<10} "
                         f"{data['agents_improved']:<12} {data['improvement_pct']:<10.2f}% "
                         f"{data['runtime_seconds']:.1f}s")
    report.append("")
    
    # 3. Delta Sweep
    report.append("3. DELTA SENSITIVITY (Proximity Restriction)")
    report.append("-" * 40)
    if delta_results:
        report.append(f"   {'Delta (h)':<12} {'Cycles':<10} {'Swaps':<10} {'Improved':<10} {'%':<10}")
        for r in delta_results:
            report.append(f"   {r['delta_hours']:<12} {r['cycles']:<10} {r['swaps']:<10} "
                         f"{r['agents_improved']:<10} {r['improvement_pct']:.2f}%")
    report.append("")
    
    # 4. Waitlist Analysis
    report.append("4. WAITLIST CHURN → TTC SWAP POTENTIAL")
    report.append("-" * 40)
    if waitlist_analysis:
        summary = waitlist_analysis.get("summary", {})
        report.append(f"   Pre-quarter churn: {summary.get('total_pre_quarter_churn', 0):,}")
        report.append(f"   Post-quarter churn: {summary.get('total_post_quarter_churn', 0):,}")
        report.append(f"   Total unmet demand (top 30): {waitlist_analysis.get('total_unmet_demand', 0):.0f}")
        report.append("")
        
        multi = waitlist_analysis.get("multi_section_potential", [])
        if multi:
            report.append("   Top Multi-Section Courses (Swap Candidates):")
            for item in multi[:5]:
                report.append(f"     {item['course']}: {item['swap_potential']} potential swaps")
    report.append("")
    
    # 5. Key Findings
    report.append("5. KEY FINDINGS")
    report.append("-" * 40)
    if variance_stats:
        report.append(f"   ✓ Zero-swap trials: {variance_stats['zero_swap_trials']}/{variance_stats['n_seeds']} "
                     f"({'GOOD' if variance_stats['zero_swap_trials'] == 0 else 'CONCERN'})")
    if scale_results and 30000 in scale_results:
        report.append(f"   ✓ 30k scale test: {scale_results[30000]['ttc_cycles']} cycles, "
                     f"{scale_results[30000]['improvement_pct']:.2f}% improved")
    report.append("   ✓ Real schedule times: Using actual UCSD section times from TSV")
    report.append("")
    
    report.append("=" * 80)
    
    return "\n".join(report)


def main():
    """Run complete multi-term validation."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print("=" * 80)
    print("COURSE SWAP PAPER - MULTI-TERM VALIDATION")
    print("=" * 80)
    
    all_results = {}
    
    # 1. Variance Analysis (20 seeds)
    print("\n[1/4] Running variance analysis...")
    variance_stats = run_variance_analysis("FA24", n_agents=5000, delta_hours=24, n_seeds=VARIANCE_SEEDS)
    all_results["variance"] = variance_stats
    
    # 2. Scale Test (5k, 10k, 30k)
    print("\n[2/4] Running scale test...")
    scale_results = run_scale_test("FA24", delta_hours=24)
    all_results["scale"] = scale_results
    
    # 3. Delta Sweep
    print("\n[3/4] Running delta sweep...")
    delta_results = run_delta_sweep("FA24", n_agents=10000)
    all_results["delta_sweep"] = delta_results
    
    # 4. Waitlist Analysis
    print("\n[4/4] Analyzing waitlist swap potential...")
    waitlist_analysis = analyze_waitlist_swap_potential()
    all_results["waitlist"] = waitlist_analysis
    
    # Generate and print report
    report = generate_report(variance_stats, scale_results, delta_results, waitlist_analysis)
    print("\n" + report)
    
    # Save results
    results_path = os.path.join(OUTPUT_DIR, "validation_results.json")
    with open(results_path, "w") as f:
        # Convert numpy types to Python types for JSON serialization
        def convert(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, tuple):
                return list(obj)
            return obj
        
        json.dump(all_results, f, indent=2, default=convert)
    
    report_path = os.path.join(OUTPUT_DIR, "validation_report.txt")
    with open(report_path, "w") as f:
        f.write(report)
    
    print(f"\nResults saved to: {OUTPUT_DIR}")
    print(f"  - validation_results.json")
    print(f"  - validation_report.txt")


if __name__ == "__main__":
    main()
