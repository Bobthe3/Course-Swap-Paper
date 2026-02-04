# Course Swap – Phase 2: Stochastic Simulation Engine

## Overview

Phase 2 builds a "Digital Twin" simulation of UCSD course enrollment to compare:
- **Baseline**: Serial Dictatorship (current system)
- **Intervention**: TTC-based Aftermarket Swap

## Architecture

```
phase2/
├── CLAUDE.md              # This file
├── requirements.txt       # Additional dependencies
├── archetypes.py          # Student archetype definitions
├── agents.py              # Virtual student agent class
├── courses.py             # Course/section model
├── serial_dictatorship.py # Baseline enrollment simulation
├── ttc.py                 # Top Trading Cycles algorithm
├── simulation.py          # Main simulation runner
├── analysis.py            # Results analysis and visualization
└── data/
    └── results/           # Simulation outputs
```

## Imports from Phase 1

The simulation uses these Phase 1 outputs:
- `../phase1/data/enrollment_velocity_curve.csv` → Arrival rate distribution (λ)
- `../phase1/data/time_utility_index.json` → Time-of-day desirability weights
- `../phase1/data/gridlock_baseline.json` → Addressable market sizing

## Agent Design

### Archetypes (from PRD Section 4.1)

Each virtual student is assigned to a major-based archetype:

| Archetype | % of Pop | Required Courses | Time Preference |
|-----------|----------|------------------|-----------------|
| CS Junior | 15% | CSE 101, CSE 105, CSE 110 | Morning/Afternoon |
| CS Senior | 10% | CSE 120, CSE 130, CSE 140 | Flexible |
| Bio Freshman | 12% | BILD 1, CHEM 6A | Morning |
| Bio Sophomore | 10% | BILD 2, CHEM 6B, CHEM 6C | Morning |
| Econ Major | 10% | ECON 1, ECON 100A/B/C | Afternoon |
| Math Major | 8% | MATH 18, MATH 20A-E | Morning |
| Engineering | 12% | PHYS 2A/B/C, MAE 101 | Flexible |
| Humanities | 15% | Various GE courses | Afternoon/Evening |
| Undeclared | 8% | GE courses only | Flexible |

### Utility Function

```
U(section) = W_req + W_time + ε

Where:
- W_req = 1.0 if required for major, 0.5 if elective, 0.0 otherwise
- W_time = Time-of-day desirability from Phase 1 (0-1 scale)
- ε ~ N(0, 0.1) random noise for individual variance
```

## Simulation States

### State 0: Serial Dictatorship (Baseline)

1. Generate N=10,000 agents with archetype-based preferences
2. Assign arrival times based on enrollment velocity curve (λ distribution)
3. Process agents in arrival order:
   - Each agent selects highest-utility available section
   - If no seats available, add to waitlist
4. Output: Baseline satisfaction scores

### State 1: TTC Aftermarket (Intervention)

1. Trigger: 48 hours after State 0 closes
2. Identify dissatisfied agents (enrolled in suboptimal time slot)
3. Build preference graph:
   - Students point to preferred sections
   - Sections point to enrolled students (swap priority)
4. Execute TTC:
   - Find cycles in preference graph
   - Clear all cycles (execute swaps)
   - Repeat until no cycles remain
5. Output: Post-swap satisfaction scores

## Key Parameters to Test

### Proximity Restrictions (δ)

To prevent "Senior Holding" gaming, test swap validity constraints:

| δ Value | Description | Expected Effect |
|---------|-------------|-----------------|
| 1 hour | Very restrictive | Low liquidity, high security |
| 4 hours | Moderate | Balanced trade-off |
| 12 hours | Permissive | Higher liquidity, some risk |
| 24 hours | Very permissive | Maximum liquidity, gaming risk |

### Swap Limits

- Each agent limited to 1 successful swap per course
- Prevents high-frequency trading behavior

## Success Metrics (KPIs)

1. **Welfare Improvement**: % of students with higher utility after TTC
   - Target: >15% improvement

2. **Waitlist Clearance**: % reduction in waitlist size
   - Measure multi-way trades that FIFO misses

3. **Strategy Robustness**: P(Senior Hold strategy profitable)
   - Target: <2%

4. **Liquidity**: Number of successful swaps per proximity restriction level

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run simulation with default parameters
python simulation.py

# Run with specific proximity restriction
python simulation.py --delta 4

# Run sensitivity analysis
python simulation.py --sweep-delta

# Analyze results
python analysis.py
```

## Current Status

- [ ] Create archetype definitions
- [ ] Build agent generator
- [ ] Implement course/section model
- [ ] Implement Serial Dictatorship baseline
- [ ] Implement TTC algorithm
- [ ] Run comparative simulations
- [ ] Analyze results and generate report
