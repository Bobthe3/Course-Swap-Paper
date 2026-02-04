# Theoretical Foundations: Course Swap Paper

## Table of Contents
1. [What is Delta (δ)?](#what-is-delta-δ)
2. [Agent Assumptions](#agent-assumptions)
3. [Characterizing UCSD's Current System](#characterizing-ucsds-current-system)
4. [Proving Pareto Optimality](#proving-pareto-optimality)
5. [Related Work: Where Has This Been Done?](#related-work)
6. [Alternative Mechanisms](#alternative-mechanisms)
7. [User-Facing Explanation](#user-facing-explanation)
8. [Regulatory Considerations](#regulatory-considerations)

---

## 1. What is Delta (δ)? <a name="what-is-delta-δ"></a>

### Definition

Delta (δ) is a **proximity restriction** that limits who can swap with whom based on their enrollment priority. It measures the maximum allowable difference in "arrival time" (enrollment priority) between two students who want to swap.

### Intuitive Explanation

Think of enrollment like a queue at a concert venue:
- **Seniors** are at the front (early arrival time, high priority)
- **Freshmen** are near the back (late arrival time, low priority)

**δ = 1 hour** means: "You can only swap with someone who was within 1 hour of you in the original queue"
- Seniors can only swap with other seniors
- Very restrictive, few swaps possible

**δ = 168 hours (1 week)** means: "You can swap with almost anyone"
- Seniors can swap with freshmen
- Very permissive, many swaps possible

### Why Does δ Matter?

| δ Value | Meaning | Pros | Cons |
|---------|---------|------|------|
| **Small (1-4 hrs)** | Only swap with peers | Preserves priority fairness | Few swaps, limited welfare gains |
| **Medium (12-24 hrs)** | Swap within similar cohorts | Balanced trade-off | Moderate liquidity |
| **Large (48-168 hrs)** | Swap across cohorts | Maximum welfare gains | Risk of "gaming" |

### The Gaming Risk: Senior Holding

With a large δ, a senior could:
1. Intentionally enroll in a suboptimal section they don't want
2. Wait for a freshman to get "stuck" in their preferred section
3. Propose a swap that benefits both, but the senior gains more

This is called **"senior holding"** or **strategic manipulation**. Small δ values prevent this because seniors can only swap with other seniors (who have similar power).

### Our Recommendation: δ = 24 hours

Based on simulation results:
- **δ = 24 hours** provides 134 swaps (2.7% of students improved)
- This is a 282 utility gain with 0 students made worse off
- Balances liquidity vs. gaming risk

---

## 2. Agent Assumptions <a name="agent-assumptions"></a>

### Who Are the Agents?

Each "agent" in our simulation represents a virtual UCSD undergraduate student.

### Agent Properties

| Property | How It's Determined | Realistic Basis |
|----------|---------------------|-----------------|
| **Archetype** | Sampled from 14 major clusters | UCSD enrollment by major data |
| **Arrival Time** | Exponential distribution (λ from Phase 1) | Enrollment velocity curves |
| **Time Preference** | Set by archetype | Morning=Bio/Eng, Afternoon=CS/Econ |
| **Required Courses** | Set by archetype | UCSD major requirements |
| **Noise Factor** | ε ~ N(0, 0.1) | Individual variation |

### Utility Function

Each agent computes utility for a section as:

```
U(section) = W_req + W_time - W_conflict + ε

Where:
- W_req = 1.0 (required course) / 0.5 (elective) / 0.0 (other)
- W_time = Personal time preference (0.2 to 1.0)
- W_conflict = 2.0 if section conflicts with existing schedule
- ε = Individual noise ~ N(0, 0.1)
```

### Key Assumptions

1. **Truthful Reporting**: Agents report their true preferences
   - *Reality*: Students may strategically misreport (addressed in Section 6)

2. **Single-Valued Time Preferences**: Each archetype has one preferred time band
   - *Reality*: Preferences may be more complex (work schedules, etc.)

3. **Independent Courses**: Utility is additive across courses
   - *Reality*: Some course combinations are complementary/substitute

4. **No External Constraints**: No job schedules, athletics, etc.
   - *Reality*: Many students have external commitments

5. **Homogeneous Within Archetype**: All CS juniors have same preferences
   - *Reality*: Individual variation exists (captured partially by ε)

### Archetype Distribution

| Archetype | Population % | Time Pref | Key Courses |
|-----------|-------------|-----------|-------------|
| CS/CE Lower | 8% | afternoon | CSE 11, 12, MATH 20A/B |
| CS/CE Upper | 7% | afternoon | CSE 100, 101, 105 |
| ECE/MAE | 6% | morning | PHYS 2A/B/C, MATH 20A-D |
| Data Science | 4% | afternoon | DSC 10, 20, 30 |
| Biology Lower | 8% | morning | BILD 1/2/3, CHEM 6A/B/C |
| Biology Upper | 7% | morning | BIMM 100, BICD 100 |
| Physical Sciences | 8% | morning | CHEM 6A/B/C, PHYS 2A/B/C |
| Economics | 6% | afternoon | ECON 1, 100A/B |
| Psychology/CogSci | 8% | afternoon | COGS 1, PSYC 1 |
| Political/Sociology | 4% | afternoon | POLI 10/11, SOCI 1 |
| Arts/Humanities | 10% | afternoon | VIS 1, MUS 15 |
| GE Focus | 12% | flexible | WCWP, CAT, DOC, MMW |
| Mathematics | 3% | morning | MATH 20A-E, 18 |
| Business/Mgmt | 9% | afternoon | MGT 103, ECON 1 |

---

## 3. Characterizing UCSD's Current System <a name="characterizing-ucsds-current-system"></a>

### What UCSD Uses: Serial Dictatorship

UCSD's enrollment system is a variant of **Serial Dictatorship** (also called **Priority Mechanism**):

1. Students are assigned a **priority order** based on:
   - Class standing (Seniors > Juniors > Sophomores > Freshmen)
   - Units completed
   - Random tiebreaker

2. Students enroll **in priority order**:
   - Each student, when their turn comes, selects courses
   - They get their first choice if seats available
   - If not, they're waitlisted

3. **Waitlist operates FIFO** (First-In-First-Out):
   - When a seat opens, first person on waitlist gets it
   - No consideration of multi-way trades

### Formal Properties of Serial Dictatorship

| Property | Serial Dictatorship | Implication |
|----------|---------------------|-------------|
| **Strategy-proof** | YES | No benefit to lying about preferences |
| **Pareto-efficient** | YES (at time of allocation) | No waste at initial allocation |
| **Pareto-optimal after changes?** | NO | Once preferences change, waste emerges |
| **Fair (envy-free)** | NO | Lower-priority students may envy higher |
| **Respects priorities** | YES | Seniors get priority |

### The Problem: Post-Allocation Inefficiency

Serial Dictatorship is Pareto-efficient **at the moment of allocation**. However:

1. **Preferences change** after initial enrollment
   - Student discovers course is harder than expected
   - Schedule conflict emerges with job/athletics
   - Friend is in different section

2. **FIFO waitlist misses multi-way trades**
   - Alice wants Bob's section, Bob wants Carol's, Carol wants Alice's
   - FIFO cannot detect or execute this 3-way swap
   - All three remain stuck in suboptimal sections

3. **Schedule conflicts are not optimized**
   - When enrolling course-by-course, students may create conflicts
   - No mechanism exists to resolve conflicts via swaps

### Evidence from Our Simulation

- 32.8% of agents had schedule conflicts after Serial Dictatorship
- TTC found 87 cycles of mutually beneficial swaps
- 186 agents improved, 0 got worse
- Total welfare gain: +488.53 utility units

**Conclusion**: The current system is NOT Pareto optimal after enrollment closes.

---

## 4. Proving Pareto Optimality <a name="proving-pareto-optimality"></a>

### Definition: Pareto Optimality

An allocation is **Pareto optimal** if and only if there is NO reallocation that:
- Makes at least one person better off, AND
- Makes no one worse off

### How We Prove Non-Optimality

To prove UCSD's system is NOT Pareto optimal, we need to find **at least one Pareto improvement**—a reallocation where some students gain and none lose.

### Our Proof

**Theorem**: The allocation produced by Serial Dictatorship is not Pareto optimal.

**Proof**: By construction.

1. Run Serial Dictatorship simulation with 5,000 agents
2. Apply TTC algorithm with δ = 24 hours
3. Results:
   - 134 agents strictly improved their utility
   - 0 agents had their utility decreased
   - 4,866 agents were unaffected

Since we found reallocations that improve some agents without harming any, the original allocation was not Pareto optimal. ∎

### Important Caveats

1. **Model Validity**: This proof holds for our model, which makes simplifying assumptions
2. **Strategy-Proofness**: TTC is strategy-proof (Roth, 1982), so agents have no incentive to misreport
3. **Individual Rationality**: TTC only executes swaps that benefit all parties

### Ensuring TTC Output is Pareto Optimal

**Claim**: After TTC terminates, the resulting allocation IS Pareto optimal (within the swap-eligible set).

**Proof Sketch**:
1. TTC only executes a swap when all parties strictly benefit
2. TTC terminates when no more beneficial swaps exist
3. At termination, no group of agents can improve by trading among themselves
4. Therefore, the allocation is in the **core** (core-stable)
5. Core-stable allocations are Pareto optimal

This is a well-known result from Shapley & Scarf (1974).

---

## 5. Related Work: Where Has This Been Done? <a name="related-work"></a>

### Historical Context

| Year | Authors | Contribution |
|------|---------|--------------|
| 1974 | Shapley & Scarf | Proved TTC finds core-stable allocations |
| 1982 | Roth | Proved TTC is strategy-proof |
| 1999 | Abdulkadiroglu & Sonmez | Extended TTC to housing with existing tenants |
| 2003 | Abdulkadiroglu & Sonmez | Applied TTC to school choice |
| 2011 | Budish | A-CEEI for course allocation (Wharton) |

### Real-World Implementations

#### 1. New Orleans School Choice (2012)
- Problem: Assigning students to public schools
- Previous: Boston mechanism (not strategy-proof)
- New: TTC-based mechanism
- Result: More students got preferred schools

#### 2. Kidney Exchange (Roth, Sonmez, Unver, 2004)
- Problem: Matching kidney donors with recipients
- TTC extended to "Top Trading Cycles and Chains" (TTCC)
- Now used by national kidney exchange programs
- Alvin Roth won 2012 Nobel Prize partly for this work

#### 3. Harvard Business School Draft (mid-1990s)
- Problem: Allocating oversubscribed courses
- Mechanism: Round-robin draft with strategic bidding
- Issue: Students manipulate preferences, reducing efficiency

#### 4. Wharton CourseMatch (2013)
- Problem: MBA course allocation
- Mechanism: Approximate CEEI (Budish's algorithm)
- Students report preferences over entire schedules
- Uses market-clearing prices (fake currency)

### How Our Work Differs

| Aspect | Previous Work | Our Contribution |
|--------|---------------|------------------|
| **Focus** | Initial allocation | Post-allocation aftermarket |
| **Setting** | MBA/Business schools | Large public university |
| **Scale** | ~900 students | ~30,000 students |
| **Constraint** | δ restriction | Novel proximity constraint for fairness |
| **Data** | Surveys/experiments | Real enrollment data |

---

## 6. Alternative Mechanisms <a name="alternative-mechanisms"></a>

### Comparison of Mechanisms

| Mechanism | Strategy-Proof? | Pareto-Efficient? | Fair? | Practical? |
|-----------|-----------------|-------------------|-------|------------|
| **Serial Dictatorship** | YES | YES (initial) | NO | YES |
| **FIFO Waitlist** | YES | NO | Partial | YES |
| **TTC Aftermarket** | YES | YES | Partial | YES |
| **A-CEEI (Budish)** | Approx. | YES | YES | Complex |
| **Bidding (HBS-style)** | NO | NO | NO | YES |
| **Deferred Acceptance** | YES | NO | YES | Medium |

### Could Another Mechanism Be Better?

#### Option 1: A-CEEI (Approximate Competitive Equilibrium from Equal Incomes)

**How it works**:
1. Give each student equal "fake money"
2. Set prices for each course section
3. Find prices where supply ≈ demand
4. Students "buy" their preferred affordable schedule

**Pros**:
- Considers entire schedules (not course-by-course)
- Approximately fair (equal budgets)
- High social welfare

**Cons**:
- Computationally expensive (NP-hard)
- Requires students to rank entire schedules (complex UI)
- Only approximately strategy-proof

**Verdict**: Better for initial allocation, but overkill for aftermarket swaps.

#### Option 2: Deferred Acceptance (Gale-Shapley)

**How it works**:
1. Students propose to preferred courses
2. Courses tentatively accept top bidders
3. Rejected students propose to next choice
4. Repeat until stable

**Pros**:
- Strategy-proof (for proposing side)
- Stable matchings

**Cons**:
- Designed for one-to-one matching
- Doesn't handle schedule conflicts well
- Not Pareto-efficient

**Verdict**: Not ideal for course allocation.

#### Option 3: Combinatorial Auction

**How it works**:
1. Students bid on bundles of courses
2. Optimization finds welfare-maximizing allocation

**Pros**:
- Maximizes social welfare
- Handles complementarities

**Cons**:
- Not strategy-proof (students can manipulate bids)
- Computationally expensive
- Complex for students to use

**Verdict**: Theoretically optimal but practically difficult.

### Our Recommendation

**Keep Serial Dictatorship for initial allocation + Add TTC aftermarket**

Rationale:
1. Serial Dictatorship is simple, fair (respects priority), and strategy-proof
2. TTC aftermarket captures "missed trades" from preference changes
3. Combined system is Pareto-improving over current system
4. Minimal changes to existing infrastructure

---

## 7. User-Facing Explanation <a name="user-facing-explanation"></a>

### For Students: How Course Swap Works

#### The Problem
Have you ever been stuck in a section you don't want, while knowing someone else would happily trade with you? The current waitlist system can't help because it only does one-way drops, not trades.

#### The Solution: Course Swap
Course Swap finds **mutually beneficial trades** between students.

#### How It Works (Simple Version)

1. **You tell us what you want**: "I'd prefer the 10am section instead of my current 2pm section"

2. **We find matches**: Maybe there's someone in the 10am section who wants your 2pm slot!

3. **We execute the trade**: Both of you get moved simultaneously. No risk of losing your seat.

4. **Everyone wins**: You only get moved if it makes you better off.

#### Example

> **Alice** has MATH 20A at 2pm but wants 10am (she works afternoons)
> 
> **Bob** has MATH 20A at 10am but wants 2pm (he's not a morning person)
> 
> **Without Course Swap**: Both stuck. Alice might drop the class entirely.
> 
> **With Course Swap**: System detects the match, swaps them both. Everyone happy!

#### The Magic: It Can Find Complex Trades

Sometimes there's no direct swap partner. But Course Swap can find **chains**:

> **Alice** (2pm) wants 10am
> 
> **Bob** (10am) wants 4pm
> 
> **Carol** (4pm) wants 2pm
> 
> **Solution**: Alice → 10am, Bob → 4pm, Carol → 2pm. Everyone improves!

#### Fairness Rules

To keep things fair, you can only swap with students who enrolled around the same time as you. Seniors can swap with seniors, but can't "steal" from freshmen.

---

## 8. Regulatory Considerations <a name="regulatory-considerations"></a>

### Legal/Policy Issues

#### 1. FERPA Compliance
- Course Swap involves sharing enrollment information
- Must ensure student privacy is protected
- Solution: Anonymous matching—students never see who they're trading with

#### 2. Title IX / Non-Discrimination
- Algorithm must not discriminate based on protected characteristics
- Our mechanism is **anonymous** and **strategy-proof**
- Swaps are based only on preferences, not identity

#### 3. Accessibility
- Must work for students with disabilities
- Solution: Alternative formats, screen-reader compatible UI

### Institutional Considerations

#### 1. Integration with Existing Systems
- Must integrate with WebReg, TritonLink
- API design for real-time seat updates
- Audit trail for all swaps

#### 2. Edge Cases
- What if a swap is executed but one student drops?
- What about prerequisite violations?
- How to handle instructor consent requirements?

#### 3. Gaming Prevention
- δ restriction limits cross-priority trading
- Single-swap limit per course per student
- Audit logs to detect abuse

### Transparency Requirements

Students should be able to understand:
1. **Why** a swap happened (or didn't)
2. **How** their ranking affected outcomes
3. **What** their current position is

The mechanism should not be a "black box."

---

## References

1. Shapley, L., & Scarf, H. (1974). On cores and indivisibility. *Journal of Mathematical Economics*, 1, 23-37.

2. Roth, A. E. (1982). Incentive compatibility in a market with indivisible goods. *Economics Letters*, 9(2), 127-132.

3. Abdulkadiroğlu, A., & Sönmez, T. (2003). School choice: A mechanism design approach. *American Economic Review*, 93(3), 729-747.

4. Budish, E. (2011). The combinatorial assignment problem: Approximate competitive equilibrium from equal incomes. *Journal of Political Economy*, 119(6), 1061-1103.

5. Roth, A. E., Sönmez, T., & Ünver, M. U. (2004). Kidney exchange. *Quarterly Journal of Economics*, 119(2), 457-488.

6. Budish, E., & Cantillon, E. (2012). The multi-unit assignment problem: Theory and evidence from course allocation at Harvard. *American Economic Review*, 102(5), 2237-2271.
