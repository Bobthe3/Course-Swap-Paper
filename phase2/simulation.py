"""
Main simulation runner for Course Swap experiment.

Compares Serial Dictatorship (baseline) vs TTC Aftermarket (intervention)
across different parameter settings.

UPDATED: 
- Schedule conflict modeling
- Waitlist integration options
- Enhanced metrics
"""

import os
import json
import argparse
from typing import Dict, List, Tuple
from dataclasses import dataclass, asdict
import numpy as np

from agents import Agent, AgentGenerator
from courses import get_registry, reset_registry
from serial_dictatorship import SerialDictatorshipSimulator
from ttc import TTCAlgorithm, WaitlistIntegratedTTC, run_ttc_aftermarket


@dataclass
class SimulationConfig:
    """Configuration for a simulation run."""
    n_agents: int = 10000
    seed: int = 42
    max_courses_per_agent: int = 4
    delta_hours: float = 24.0  # Proximity restriction for TTC
    max_swaps_per_agent: int = 1
    use_waitlist_integration: bool = False  # Enable waitlist-inclusive chains


@dataclass
class SimulationResults:
    """Results from a complete simulation run."""
    config: SimulationConfig
    
    # Baseline (Serial Dictatorship) results
    baseline_enrollments: int = 0
    baseline_waitlisted: int = 0
    baseline_conflict_skips: int = 0  # NEW: courses skipped due to conflicts
    baseline_mean_utility: float = 0.0
    baseline_utility_distribution: List[float] = None
    
    # Aftermarket (TTC) results
    ttc_cycles: int = 0
    ttc_swaps: int = 0
    ttc_chains: int = 0  # NEW: waitlist-inclusive chains
    ttc_promotions: int = 0  # NEW: waitlist promotions
    ttc_utility_gain: float = 0.0
    ttc_courses_with_swaps: int = 0
    
    # Comparison metrics
    post_ttc_mean_utility: float = 0.0
    welfare_improvement_pct: float = 0.0  # % agents with higher utility
    agents_improved: int = 0
    agents_unchanged: int = 0
    agents_worse: int = 0  # Should be 0 for valid TTC


def run_simulation(config: SimulationConfig) -> SimulationResults:
    """
    Run a complete simulation with given configuration.
    
    Steps:
    1. Generate agents
    2. Run Serial Dictatorship (baseline) with conflict detection
    3. Run TTC Aftermarket (intervention) with optional waitlist integration
    4. Compare results
    """
    print(f"\n{'='*60}")
    print(f"Running Simulation")
    print(f"  Agents: {config.n_agents}")
    print(f"  Seed: {config.seed}")
    print(f"  Delta: {config.delta_hours} hours")
    print(f"  Waitlist Integration: {config.use_waitlist_integration}")
    print(f"{'='*60}\n")
    
    # Reset course registry
    reset_registry()
    
    # Generate agents
    print("1. Generating agents...")
    generator = AgentGenerator(n_agents=config.n_agents, seed=config.seed)
    agents = generator.generate()
    print(f"   Generated {len(agents)} agents")
    
    # Run baseline
    print("\n2. Running Serial Dictatorship (Baseline)...")
    baseline_sim = SerialDictatorshipSimulator(
        agents=agents,
        max_courses_per_agent=config.max_courses_per_agent
    )
    baseline_results = baseline_sim.run()
    
    print(f"   Enrollments: {baseline_results['total_enrollments']}")
    print(f"   Waitlisted: {baseline_results['total_waitlisted']}")
    print(f"   Conflict skips: {baseline_results.get('conflict_skips', 0)}")
    print(f"   Mean utility: {baseline_results['mean_utility']:.3f}")
    
    # Record baseline utilities
    baseline_utilities = baseline_results["agent_utilities"]
    
    # Run TTC aftermarket
    print(f"\n3. Running TTC Aftermarket (δ = {config.delta_hours}h)...")
    
    ttc, ttc_results = run_ttc_aftermarket(
        agents=agents,
        delta_hours=config.delta_hours,
        use_waitlist_integration=config.use_waitlist_integration,
    )
    
    # Extract results based on mode
    if config.use_waitlist_integration:
        ttc_cycles = ttc_results.get("total_swaps", 0) // 2  # Approximate
        ttc_swaps = ttc_results.get("total_swaps", 0)
        ttc_chains = ttc_results.get("total_chains", 0)
        ttc_promotions = ttc_results.get("total_promotions", 0)
        ttc_utility_gain = ttc_results.get("total_utility_gain", 0)
        ttc_courses_with_swaps = 0  # Not tracked in this mode
        
        print(f"   Swaps: {ttc_swaps}")
        print(f"   Chains: {ttc_chains}")
        print(f"   Promotions: {ttc_promotions}")
        print(f"   Utility gain: {ttc_utility_gain:.2f}")
    else:
        ttc_cycles = ttc_results.get("total_cycles", 0)
        ttc_swaps = ttc_results.get("total_swaps", 0)
        ttc_chains = 0
        ttc_promotions = 0
        ttc_utility_gain = ttc_results.get("total_utility_gain", 0)
        ttc_courses_with_swaps = ttc_results.get("courses_with_swaps", 0)
        
        print(f"   Cycles: {ttc_cycles}")
        print(f"   Swaps: {ttc_swaps}")
        print(f"   Utility gain: {ttc_utility_gain:.2f}")
    
    # Calculate post-TTC utilities
    print("\n4. Calculating welfare metrics...")
    post_ttc_utilities = {a.agent_id: a.get_current_utility() for a in agents}
    
    # Compare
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
    
    post_mean = np.mean(list(post_ttc_utilities.values()))
    welfare_improvement = improved / len(agents) * 100
    
    print(f"   Agents improved: {improved} ({welfare_improvement:.1f}%)")
    print(f"   Agents unchanged: {unchanged}")
    print(f"   Agents worse: {worse}")
    print(f"   Post-TTC mean utility: {post_mean:.3f}")
    
    # Build results
    results = SimulationResults(
        config=config,
        baseline_enrollments=baseline_results["total_enrollments"],
        baseline_waitlisted=baseline_results["total_waitlisted"],
        baseline_conflict_skips=baseline_results.get("conflict_skips", 0),
        baseline_mean_utility=baseline_results["mean_utility"],
        baseline_utility_distribution=list(baseline_utilities.values()),
        ttc_cycles=ttc_cycles,
        ttc_swaps=ttc_swaps,
        ttc_chains=ttc_chains,
        ttc_promotions=ttc_promotions,
        ttc_utility_gain=ttc_utility_gain,
        ttc_courses_with_swaps=ttc_courses_with_swaps,
        post_ttc_mean_utility=post_mean,
        welfare_improvement_pct=welfare_improvement,
        agents_improved=improved,
        agents_unchanged=unchanged,
        agents_worse=worse,
    )
    
    return results


def run_delta_sweep(base_config: SimulationConfig) -> List[SimulationResults]:
    """
    Run simulations across different delta values.
    
    Tests proximity restrictions: 1hr, 4hrs, 12hrs, 24hrs
    """
    delta_values = [1, 4, 12, 24]
    results = []
    
    for delta in delta_values:
        config = SimulationConfig(
            n_agents=base_config.n_agents,
            seed=base_config.seed,
            max_courses_per_agent=base_config.max_courses_per_agent,
            delta_hours=delta,
            max_swaps_per_agent=base_config.max_swaps_per_agent,
            use_waitlist_integration=base_config.use_waitlist_integration,
        )
        result = run_simulation(config)
        results.append(result)
    
    return results


def run_comparison(base_config: SimulationConfig) -> Dict:
    """
    Run comparison between basic TTC and waitlist-integrated TTC.
    """
    print("\n" + "="*80)
    print("COMPARISON: Basic TTC vs Waitlist-Integrated TTC")
    print("="*80)
    
    # Run basic TTC
    config_basic = SimulationConfig(
        n_agents=base_config.n_agents,
        seed=base_config.seed,
        max_courses_per_agent=base_config.max_courses_per_agent,
        delta_hours=base_config.delta_hours,
        use_waitlist_integration=False,
    )
    print("\n--- Basic TTC ---")
    results_basic = run_simulation(config_basic)
    
    # Run waitlist-integrated TTC
    config_waitlist = SimulationConfig(
        n_agents=base_config.n_agents,
        seed=base_config.seed,
        max_courses_per_agent=base_config.max_courses_per_agent,
        delta_hours=base_config.delta_hours,
        use_waitlist_integration=True,
    )
    print("\n--- Waitlist-Integrated TTC ---")
    results_waitlist = run_simulation(config_waitlist)
    
    # Summary
    print("\n" + "="*80)
    print("COMPARISON SUMMARY")
    print("="*80)
    print(f"{'Metric':<30} {'Basic TTC':>15} {'Waitlist TTC':>15} {'Improvement':>15}")
    print("-"*80)
    
    print(f"{'Swaps':<30} {results_basic.ttc_swaps:>15} {results_waitlist.ttc_swaps:>15} "
          f"{results_waitlist.ttc_swaps - results_basic.ttc_swaps:>+15}")
    print(f"{'Chains':<30} {results_basic.ttc_chains:>15} {results_waitlist.ttc_chains:>15} "
          f"{results_waitlist.ttc_chains:>+15}")
    print(f"{'Promotions':<30} {results_basic.ttc_promotions:>15} {results_waitlist.ttc_promotions:>15} "
          f"{results_waitlist.ttc_promotions:>+15}")
    print(f"{'Agents Improved':<30} {results_basic.agents_improved:>15} {results_waitlist.agents_improved:>15} "
          f"{results_waitlist.agents_improved - results_basic.agents_improved:>+15}")
    print(f"{'Improvement %':<30} {results_basic.welfare_improvement_pct:>14.1f}% {results_waitlist.welfare_improvement_pct:>14.1f}% "
          f"{results_waitlist.welfare_improvement_pct - results_basic.welfare_improvement_pct:>+14.1f}%")
    print("="*80)
    
    return {
        "basic": results_basic,
        "waitlist": results_waitlist,
    }


def save_results(results: List[SimulationResults], output_dir: str):
    """Save results to JSON files."""
    os.makedirs(output_dir, exist_ok=True)
    
    summary = []
    for r in results:
        # Convert to dict, excluding large arrays
        d = {
            "delta_hours": r.config.delta_hours,
            "n_agents": r.config.n_agents,
            "use_waitlist_integration": r.config.use_waitlist_integration,
            "baseline_mean_utility": r.baseline_mean_utility,
            "baseline_waitlisted": r.baseline_waitlisted,
            "baseline_conflict_skips": r.baseline_conflict_skips,
            "post_ttc_mean_utility": r.post_ttc_mean_utility,
            "ttc_cycles": r.ttc_cycles,
            "ttc_swaps": r.ttc_swaps,
            "ttc_chains": r.ttc_chains,
            "ttc_promotions": r.ttc_promotions,
            "welfare_improvement_pct": r.welfare_improvement_pct,
            "agents_improved": r.agents_improved,
            "agents_unchanged": r.agents_unchanged,
            "agents_worse": r.agents_worse,
        }
        summary.append(d)
    
    # Save summary
    path = os.path.join(output_dir, "simulation_results.json")
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults saved to: {path}")


def print_summary(results: List[SimulationResults]):
    """Print a summary table of results."""
    print("\n" + "=" * 100)
    print("SIMULATION SUMMARY")
    print("=" * 100)
    print(f"{'Delta (hrs)':<12} {'Baseline U':<12} {'Post-TTC U':<12} "
          f"{'Cycles':<10} {'Swaps':<10} {'Chains':<10} {'Promos':<10} {'Improved %':<12}")
    print("-" * 100)
    
    for r in results:
        print(f"{r.config.delta_hours:<12} {r.baseline_mean_utility:<12.3f} "
              f"{r.post_ttc_mean_utility:<12.3f} {r.ttc_cycles:<10} "
              f"{r.ttc_swaps:<10} {r.ttc_chains:<10} {r.ttc_promotions:<10} "
              f"{r.welfare_improvement_pct:<12.1f}")
    
    print("=" * 100)


def main():
    parser = argparse.ArgumentParser(description="Course Swap Simulation")
    parser.add_argument("--agents", type=int, default=10000, help="Number of agents")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--delta", type=float, default=None, help="Proximity restriction (hours)")
    parser.add_argument("--sweep-delta", action="store_true", help="Sweep delta values")
    parser.add_argument("--waitlist", action="store_true", help="Enable waitlist integration")
    parser.add_argument("--compare", action="store_true", help="Compare basic vs waitlist-integrated TTC")
    parser.add_argument("--output", type=str, default="data/results", help="Output directory")
    
    args = parser.parse_args()
    
    base_config = SimulationConfig(
        n_agents=args.agents,
        seed=args.seed,
        use_waitlist_integration=args.waitlist,
    )
    
    if args.delta is not None:
        base_config.delta_hours = args.delta
    
    if args.compare:
        # Run comparison between basic and waitlist-integrated
        comparison = run_comparison(base_config)
        results = [comparison["basic"], comparison["waitlist"]]
    elif args.sweep_delta:
        # Run sweep across delta values
        results = run_delta_sweep(base_config)
    else:
        # Run single simulation
        results = [run_simulation(base_config)]
    
    # Print and save results
    print_summary(results)
    save_results(results, args.output)


if __name__ == "__main__":
    main()
