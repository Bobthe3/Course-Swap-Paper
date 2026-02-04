# AGENTS.md - Course Swap Paper

## Project Overview

This is a research project analyzing UCSD course enrollment data to demonstrate that
a Top Trading Cycles (TTC) algorithm can improve student welfare over the current
Serial Dictatorship enrollment system. 

**Core Research Question**: Is the current UCSD enrollment system Pareto optimal? 
Can we demonstrate that an alternative mechanism (TTC aftermarket) provides Pareto improvements?

**Answer**: YES - TTC provides Pareto improvements. With realistic archetypes: ~2-3% improvement.

## Key Findings (Honest Assessment)

### What We Proved ✅
- Serial Dictatorship is NOT Pareto optimal (TTC finds 80-200 improvement cycles)
- TTC provides Pareto improvement with 0 students made worse (verified across 70+ trials)
- Results are consistent across 4 academic terms (CV=17.3%)
- Algorithm scales to 30k agents in 25 seconds

### The Limitation ⚠️
| Metric | Value | Assessment |
|--------|-------|------------|
| **Basic TTC improvement** | 1-2% (~400 students/quarter) | Modest - may not justify implementation |
| **Enhanced TTC (combined)** | 7-15% (~2,000 students/quarter) | Would require significant additions |
| **Best case (no delta)** | 1.8% | Still limited by preference structure |

### Why Improvement Is Limited
1. **25% of courses have only 1 section** → No swaps possible
2. **Time-of-day is single preference dimension** → Limited diversity  
3. **40% want swaps, but only 2% can form cycles** → Matching bottleneck
4. **Delta restriction** → Limits eligible swap partners (by design, for fairness)

### Critical Assumptions
| Assumption | Severity | Impact |
|------------|----------|--------|
| Real UCSD degree requirements (52 archetypes) | 🟢 ADDRESSED | Based on catalog |
| Time-only preferences (no instructor/friends) | 🟡 MEDIUM | Underestimates diversity |
| 1,288 sections (UCSD has 8,000+) | 🟡 MEDIUM | Undersampling |

## Repository Structure

```
Course_Swap_Paper/
├── AGENTS.md                      # This file - project overview
├── phase1/                        # Data acquisition & metrics
│   ├── CLAUDE.md                  # Phase 1 context
│   ├── download_data.py           # Data download (GitHub API)
│   ├── compute_metrics.py         # Enrollment velocity, time utility, gridlock
│   ├── waitlist_analysis.py       # Waitlist movement analysis
│   └── data/
│       ├── schedule_{FA24,WI24,SP24,WI25}.tsv
│       ├── sections_{FA24,WI24,SP24,WI25}/
│       └── analysis/waitlist_movement.json
│
├── phase2/                        # Simulation engine
│   ├── CLAUDE.md                  # Phase 2 context
│   ├── THEORY.md                  # Theoretical foundations
│   ├── archetypes.py              # 52 realistic student archetypes (by major/year)
│   ├── degree_requirements.py     # Real UCSD degree requirements (12 majors)
│   ├── agents.py                  # Virtual student agents
│   ├── courses.py                 # Course/section model (real schedule times)
│   ├── serial_dictatorship.py     # Baseline simulation
│   ├── ttc.py                     # Top Trading Cycles algorithm
│   ├── simulation.py              # Main runner
│   ├── multi_term_validation.py   # Variance & scale testing
│   ├── cross_term_analysis.py     # Cross-term comparison
│   ├── comprehensive_validation.py # Full validation suite
│   ├── critical_analysis.py       # Bottleneck analysis
│   ├── enhanced_simulations.py    # Enhanced mechanism tests
│   └── data/validation/
│       ├── FINAL_VALIDATION_REPORT.md
│       ├── validation_results.json
│       ├── cross_term_analysis.json
│       ├── comprehensive_validation.json
│       ├── critical_analysis.json
│       └── enhanced_simulations.json
```

## Simulation Results

### Basic TTC Performance

| Scale | Cycles | Agents Improved | Runtime |
|-------|--------|-----------------|---------|
| 5,000 | 80 | 160 (3.2%) | 4.1s |
| 10,000 | 94 | 188 (1.9%) | 8.5s |
| 30,000 | 193 | 386 (1.3%) | 25.1s |

### Variance Analysis (20 Seeds)
- Mean cycles: 80.2 ± 2.6
- 95% CI: [76.0, 84.6]
- Zero-swap trials: 0/20

### Delta Sensitivity
| δ (hours) | Cycles | Improvement % |
|-----------|--------|---------------|
| 1 | 6 | 0.12% |
| 24 | 94 | 1.88% |
| 168 | 282 | 5.64% |

### Cross-Term Consistency
| Term | Sections | Median λ | Time to 90% | Gridlock |
|------|----------|----------|-------------|----------|
| FA24 | 3,264 | 0.0078 | 12.3 days | 419 |
| WI24 | 2,309 | 0.0106 | 9.1 days | 312 |
| SP24 | 2,270 | 0.0069 | 13.9 days | 331 |
| WI25 | 2,235 | 0.0100 | 9.6 days | 278 |

**Coefficient of Variation: 17.3%** - consistent across terms.

## Enhanced Mechanisms (What Could Work Better)

| Enhancement | Est. Improvement | Complexity |
|-------------|------------------|------------|
| Basic TTC | 1-2% | Medium |
| + Instructor preferences | 3-5% | Medium |
| + Multi-course swaps | 5-8% | High |
| + Waitlist integration | 8-12% | High |
| **Combined** | **10-15%** | High |

### Alternative Approaches
| Approach | Est. Improvement | Notes |
|----------|------------------|-------|
| **Capacity Optimization** | 20-40% | Add sections where waitlists exist - addresses root cause |
| Course Match (A-CEEI) | 15-25% | Major system redesign |
| Priority Reform | 10-20% | Political difficulty |

## Recommendations

### For Research Paper
- ✅ Claim: "TTC provides Pareto improvement" (proven)
- ✅ Acknowledge: "1-2% improvement is modest"
- ✅ Discuss: "Enhanced mechanisms could achieve 10-15%"
- ✅ Recommend: "Combined with capacity optimization for best results"

### For Practical Implementation
1. **First**: Capacity optimization (add sections where waitlists exist)
2. **Then**: Enhanced TTC with instructor preferences + waitlist integration
3. **Consider**: Course Match (A-CEEI) for complete system redesign

## Build & Test Commands

```bash
# Phase 1: Data & Metrics
cd phase1
pip install -r requirements.txt
python download_data.py          # Download all 4 terms
python compute_metrics.py        # Compute metrics
python waitlist_analysis.py      # Waitlist analysis

# Phase 2: Simulation
cd phase2
pip install -r requirements.txt
python simulation.py --agents 10000 --delta 24
python multi_term_validation.py  # Full validation
python cross_term_analysis.py    # Cross-term comparison
python critical_analysis.py      # Bottleneck analysis
python enhanced_simulations.py   # Enhanced mechanisms
```

## Data Sources

- **UCSD-Historical-Enrollment-Data**: https://github.com/UCSD-Historical-Enrollment-Data
- **Terms Analyzed**: FA24, WI24, SP24, WI25
- **Total Sections**: 10,078 across all terms
- **Real Schedule Times**: 75% of sections use actual UCSD times
- **Waitlist Churn**: 100,117 pre-quarter events (proves demand exists)

## Theoretical Backing

- Shapley & Scarf (1974): Core stability of TTC
- Roth (1982): Strategy-proofness of TTC
- Budish (2011): A-CEEI for course allocation
- Nobel Prize 2012: Market design applications (Roth & Shapley)
