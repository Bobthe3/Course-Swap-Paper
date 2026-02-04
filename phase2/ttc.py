"""
Top Trading Cycles (TTC) algorithm implementation.

This implements the aftermarket swap mechanism (State 1) where
students can exchange course sections to improve their welfare.

UPDATED: 
- Waitlist integration with vacancy chains
- Conflict-aware swaps
- Three mechanisms: basic TTC, vacancy chains, waitlist-inclusive chains
"""

from typing import List, Dict, Set, Tuple, Optional
from agents import Agent
from courses import Section, get_registry


class TTCAlgorithm:
    """
    Top Trading Cycles algorithm for course section swaps.
    
    The algorithm iteratively finds and executes beneficial swaps:
    1. For each course, identify agents who want a different section
    2. Find pairs/cycles where swapping is mutually beneficial
    3. Execute swaps and repeat until no more improvements possible
    """
    
    def __init__(
        self,
        agents: List[Agent],
        delta_hours: float = 24.0,  # Proximity restriction
        max_swaps_per_agent: int = 1,  # Swap limit
    ):
        self.agents = {a.agent_id: a for a in agents}
        self.delta_hours = delta_hours
        self.max_swaps_per_agent = max_swaps_per_agent
        self.swap_log: List[Dict] = []
        self.swap_counts: Dict[str, int] = {}  # agent_id -> swap count
    
    def run(self, course: str) -> Dict:
        """
        Run TTC for a specific course.
        
        Returns dict with:
        - cycles_found: number of cycles/swaps cleared
        - swaps_executed: number of individual swaps
        - utility_gain: total utility improvement
        """
        registry = get_registry()
        
        sections = registry.get_sections_for_course(course)
        if len(sections) < 2:
            return {"cycles_found": 0, "swaps_executed": 0, "utility_gain": 0}
        
        cycles_found = 0
        swaps_executed = 0
        utility_gain = 0.0
        
        # Keep finding swaps until no more improvements
        max_iterations = 100  # Prevent infinite loops
        for _ in range(max_iterations):
            # Find a beneficial swap
            swap = self._find_swap(course)
            if swap is None:
                break
            
            # Execute the swap
            gain = self._execute_swap(swap, course)
            if gain > 0:
                cycles_found += 1
                swaps_executed += len(swap)
                utility_gain += gain
        
        return {
            "cycles_found": cycles_found,
            "swaps_executed": swaps_executed,
            "utility_gain": utility_gain,
        }
    
    def run_all_courses(self) -> Dict:
        """Run TTC for all courses with enrolled agents."""
        registry = get_registry()
        
        total_cycles = 0
        total_swaps = 0
        total_gain = 0.0
        course_results = {}
        
        for course in registry.courses.keys():
            result = self.run(course)
            if result["cycles_found"] > 0:
                course_results[course] = result
                total_cycles += result["cycles_found"]
                total_swaps += result["swaps_executed"]
                total_gain += result["utility_gain"]
        
        return {
            "total_cycles": total_cycles,
            "total_swaps": total_swaps,
            "total_utility_gain": total_gain,
            "courses_with_swaps": len(course_results),
            "course_results": course_results,
        }
    
    def _find_swap(self, course: str) -> Optional[List[Tuple[str, str, str]]]:
        """
        Find a beneficial swap for a course.
        
        Returns list of (agent_id, from_section, to_section) tuples,
        or None if no swap found.
        """
        registry = get_registry()
        sections = registry.get_sections_for_course(course)
        
        # Build map of section -> enrolled agents who want something else
        dissatisfied = {}  # section_id -> list of (agent, preferred_section_id)
        
        for section in sections:
            for agent_id in section.enrolled:
                agent = self.agents.get(agent_id)
                if not agent or not self._can_swap(agent_id):
                    continue
                
                # What section does this agent prefer?
                preferred = self._get_preferred_section(agent, course, section.section_id)
                if preferred:
                    if section.section_id not in dissatisfied:
                        dissatisfied[section.section_id] = []
                    dissatisfied[section.section_id].append((agent, preferred))
        
        # Look for pairwise swaps: A wants B's section, B wants A's section
        for section_id_a, agents_a in dissatisfied.items():
            for agent_a, preferred_a in agents_a:
                # Does anyone in preferred_a want section_id_a?
                if preferred_a in dissatisfied:
                    for agent_b, preferred_b in dissatisfied[preferred_a]:
                        if preferred_b == section_id_a:
                            # Found a pairwise swap!
                            if self._passes_proximity_check(agent_a, agent_b):
                                # Check that swap doesn't create conflicts
                                if self._swap_is_conflict_free(agent_a, agent_b, section_id_a, preferred_a, course):
                                    return [
                                        (agent_a.agent_id, section_id_a, preferred_a),
                                        (agent_b.agent_id, preferred_a, section_id_a),
                                    ]
        
        # Look for 3-way cycles: A->B, B->C, C->A
        for section_id_a, agents_a in dissatisfied.items():
            for agent_a, preferred_a in agents_a:
                if preferred_a not in dissatisfied:
                    continue
                for agent_b, preferred_b in dissatisfied[preferred_a]:
                    if preferred_b not in dissatisfied:
                        continue
                    for agent_c, preferred_c in dissatisfied[preferred_b]:
                        if preferred_c == section_id_a:
                            # Found a 3-way cycle!
                            if (self._passes_proximity_check(agent_a, agent_b) and
                                self._passes_proximity_check(agent_b, agent_c) and
                                self._passes_proximity_check(agent_a, agent_c)):
                                return [
                                    (agent_a.agent_id, section_id_a, preferred_a),
                                    (agent_b.agent_id, preferred_a, preferred_b),
                                    (agent_c.agent_id, preferred_b, section_id_a),
                                ]
        
        return None
    
    def _get_preferred_section(self, agent: Agent, course: str, current_section_id: str) -> Optional[str]:
        """Get the section this agent prefers over their current one."""
        registry = get_registry()
        current_section = registry.sections.get(current_section_id)
        if not current_section:
            return None
        
        current_utility = agent.compute_utility(current_section, check_conflicts=False)
        
        # Look at ranked preferences
        for pref_id in agent.preferences.get(course, []):
            if pref_id == current_section_id:
                continue
            
            pref_section = registry.sections.get(pref_id)
            if pref_section and agent.compute_utility(pref_section, check_conflicts=False) > current_utility:
                return pref_id
        
        return None
    
    def _swap_is_conflict_free(self, agent_a: Agent, agent_b: Agent, 
                                section_a: str, section_b: str, course: str) -> bool:
        """Check that swapping doesn't create schedule conflicts for either agent."""
        registry = get_registry()
        section_a_obj = registry.sections.get(section_a)
        section_b_obj = registry.sections.get(section_b)
        
        if not section_a_obj or not section_b_obj:
            return False
        
        # Temporarily remove current enrollments for this course
        # and check if new section would conflict
        
        # For agent A: would section B conflict with their OTHER courses?
        for other_course, other_sid in agent_a.enrolled_sections.items():
            if other_course == course:
                continue
            other_section = registry.sections.get(other_sid)
            if other_section and section_b_obj.conflicts_with(other_section):
                return False
        
        # For agent B: would section A conflict with their OTHER courses?
        for other_course, other_sid in agent_b.enrolled_sections.items():
            if other_course == course:
                continue
            other_section = registry.sections.get(other_sid)
            if other_section and section_a_obj.conflicts_with(other_section):
                return False
        
        return True
    
    def _execute_swap(self, swap: List[Tuple[str, str, str]], course: str) -> float:
        """
        Execute a swap cycle.
        
        swap: list of (agent_id, from_section_id, to_section_id)
        Returns total utility gain.
        """
        registry = get_registry()
        
        # Calculate utility before
        utility_before = 0.0
        for agent_id, from_id, to_id in swap:
            agent = self.agents.get(agent_id)
            from_section = registry.sections.get(from_id)
            if agent and from_section:
                utility_before += agent.compute_utility(from_section, check_conflicts=False)
        
        # Execute swaps atomically
        for agent_id, from_id, to_id in swap:
            agent = self.agents.get(agent_id)
            from_section = registry.sections.get(from_id)
            to_section = registry.sections.get(to_id)
            
            if agent and from_section and to_section:
                # Drop from current
                from_section.drop(agent_id)
                # Enroll in new
                to_section.enroll(agent_id)
                # Update agent state
                agent.enrolled_sections[course] = to_id
                # Record swap
                self.swap_counts[agent_id] = self.swap_counts.get(agent_id, 0) + 1
                self.swap_log.append({
                    "agent_id": agent_id,
                    "course": course,
                    "from_section": from_id,
                    "to_section": to_id,
                })
        
        # Calculate utility after
        utility_after = 0.0
        for agent_id, from_id, to_id in swap:
            agent = self.agents.get(agent_id)
            to_section = registry.sections.get(to_id)
            if agent and to_section:
                utility_after += agent.compute_utility(to_section, check_conflicts=False)
        
        return utility_after - utility_before
    
    def _can_swap(self, agent_id: str) -> bool:
        """Check if agent has remaining swap allowance."""
        return self.swap_counts.get(agent_id, 0) < self.max_swaps_per_agent
    
    def _passes_proximity_check(self, agent1: Agent, agent2: Agent) -> bool:
        """Check if two agents satisfy the proximity restriction."""
        priority_diff = abs(agent1.arrival_time - agent2.arrival_time)
        return priority_diff <= self.delta_hours


class WaitlistIntegratedTTC:
    """
    TTC with waitlist integration via vacancy chains.
    
    Three mechanisms:
    1. Standard TTC: enrolled-to-enrolled swaps
    2. Vacancy chains: when enrolled student swaps, promote waitlisted student
    3. Waitlist-inclusive chains: enrolled moves to section with capacity,
       waitlisted takes vacated seat
    """
    
    def __init__(
        self,
        agents: List[Agent],
        delta_hours: float = 24.0,
        max_swaps_per_agent: int = 1,
    ):
        self.all_agents = {a.agent_id: a for a in agents}
        self.delta_hours = delta_hours
        self.max_swaps_per_agent = max_swaps_per_agent
        
        # Track swaps and promotions
        self.swap_log: List[Dict] = []
        self.promotion_log: List[Dict] = []
        self.chain_log: List[Dict] = []
        self.swap_counts: Dict[str, int] = {}
    
    def run(self) -> Dict:
        """
        Run the full waitlist-integrated TTC algorithm.
        
        Returns comprehensive results dict.
        """
        total_swaps = 0
        total_promotions = 0
        total_chains = 0
        total_utility_gain = 0.0
        
        iterations = 0
        max_iterations = 50  # Prevent infinite loops
        
        while iterations < max_iterations:
            iterations += 1
            round_activity = 0
            
            # Phase 1: Standard TTC swaps (enrolled-to-enrolled)
            ttc = TTCAlgorithm(
                agents=list(self.all_agents.values()),
                delta_hours=self.delta_hours,
                max_swaps_per_agent=self.max_swaps_per_agent,
            )
            ttc.swap_counts = self.swap_counts  # Share swap counts
            ttc_results = ttc.run_all_courses()
            
            if ttc_results["total_cycles"] > 0:
                total_swaps += ttc_results["total_swaps"]
                total_utility_gain += ttc_results["total_utility_gain"]
                self.swap_log.extend(ttc.swap_log)
                self.swap_counts = ttc.swap_counts
                round_activity += ttc_results["total_cycles"]
            
            # Phase 2: Waitlist-inclusive chains
            # Find enrolled students who can move to sections WITH CAPACITY
            # and promote waitlisted students to their vacated seats
            chains = self._find_and_execute_chains()
            if chains > 0:
                total_chains += chains
                round_activity += chains
            
            # Phase 3: Promote from waitlists where sections have capacity
            promotions = self._promote_waitlisted_students()
            if promotions > 0:
                total_promotions += promotions
                round_activity += promotions
            
            # If no activity this round, we're done
            if round_activity == 0:
                break
        
        return {
            "total_swaps": total_swaps,
            "total_promotions": total_promotions,
            "total_chains": total_chains,
            "total_utility_gain": total_utility_gain,
            "iterations": iterations,
            "swap_log": self.swap_log,
            "promotion_log": self.promotion_log,
            "chain_log": self.chain_log,
        }
    
    def _find_and_execute_chains(self) -> int:
        """
        Find and execute waitlist-inclusive chains.
        
        A chain occurs when:
        1. An enrolled student wants a different section that HAS CAPACITY
        2. There's a waitlisted student for the enrolled student's current section
        3. The enrolled student moves, waitlisted student takes their seat
        
        Returns number of chains executed.
        """
        registry = get_registry()
        chains_executed = 0
        
        for course in registry.courses.keys():
            sections = registry.get_sections_for_course(course)
            
            for section in sections:
                if not section.waitlist:
                    continue  # No waitlist demand for this section
                
                # Find enrolled students who would prefer a section WITH CAPACITY
                for agent_id in list(section.enrolled):
                    agent = self.all_agents.get(agent_id)
                    if not agent:
                        continue
                    if self.swap_counts.get(agent_id, 0) >= self.max_swaps_per_agent:
                        continue
                    
                    # Find a preferred section that has capacity
                    target = self._find_available_preferred_section(agent, course, section)
                    if not target:
                        continue
                    
                    # Check that target doesn't conflict with agent's other courses
                    if agent.has_conflict_with(target):
                        continue
                    
                    # Get top waitlisted student
                    waitlisted_id = section.waitlist[0]
                    waitlisted_agent = self.all_agents.get(waitlisted_id)
                    if not waitlisted_agent:
                        continue
                    
                    # Check that this section doesn't conflict with waitlisted agent's schedule
                    if waitlisted_agent.has_conflict_with(section):
                        continue
                    
                    # Execute the chain!
                    self._execute_chain(agent, waitlisted_agent, section, target, course)
                    chains_executed += 1
                    
                    # Only one chain per section per iteration to avoid conflicts
                    break
        
        return chains_executed
    
    def _find_available_preferred_section(self, agent: Agent, course: str, 
                                          current_section: Section) -> Optional[Section]:
        """Find a section the agent prefers that has available capacity."""
        registry = get_registry()
        current_utility = agent.compute_utility(current_section, check_conflicts=False)
        
        for pref_id in agent.preferences.get(course, []):
            if pref_id == current_section.section_id:
                continue
            
            pref_section = registry.sections.get(pref_id)
            if not pref_section:
                continue
            
            # Must have capacity
            if pref_section.is_full:
                continue
            
            # Must be preferred
            if agent.compute_utility(pref_section, check_conflicts=False) <= current_utility:
                continue
            
            return pref_section
        
        return None
    
    def _execute_chain(self, enrolled_agent: Agent, waitlisted_agent: Agent,
                       from_section: Section, to_section: Section, course: str):
        """Execute a waitlist-inclusive chain."""
        # Enrolled agent moves to new section
        from_section.drop(enrolled_agent.agent_id)
        to_section.enroll(enrolled_agent.agent_id)
        enrolled_agent.enrolled_sections[course] = to_section.section_id
        self.swap_counts[enrolled_agent.agent_id] = self.swap_counts.get(enrolled_agent.agent_id, 0) + 1
        
        # Waitlisted agent takes vacated seat
        from_section.remove_from_waitlist(waitlisted_agent.agent_id)
        from_section.enroll(waitlisted_agent.agent_id)
        waitlisted_agent.enrolled_sections[course] = from_section.section_id
        if course in waitlisted_agent.waitlisted_sections:
            del waitlisted_agent.waitlisted_sections[course]
        
        # Log the chain
        self.chain_log.append({
            "enrolled_agent": enrolled_agent.agent_id,
            "waitlisted_agent": waitlisted_agent.agent_id,
            "course": course,
            "enrolled_moved_from": from_section.section_id,
            "enrolled_moved_to": to_section.section_id,
            "waitlisted_promoted_to": from_section.section_id,
        })
    
    def _promote_waitlisted_students(self) -> int:
        """
        Promote waitlisted students to sections that now have capacity.
        
        This can happen after swaps free up seats.
        Returns number of promotions.
        """
        registry = get_registry()
        promotions = 0
        
        for section in registry.sections.values():
            while not section.is_full and section.waitlist:
                waitlisted_id = section.waitlist[0]
                waitlisted_agent = self.all_agents.get(waitlisted_id)
                
                if not waitlisted_agent:
                    section.waitlist.pop(0)
                    continue
                
                # Check for conflicts with agent's current schedule
                if waitlisted_agent.has_conflict_with(section):
                    # Can't promote this student - would create conflict
                    # Move them to back of queue or skip
                    section.waitlist.pop(0)
                    continue
                
                # Promote!
                promoted_id = section.promote_from_waitlist()
                if promoted_id:
                    course = section.course
                    waitlisted_agent.enrolled_sections[course] = section.section_id
                    if course in waitlisted_agent.waitlisted_sections:
                        del waitlisted_agent.waitlisted_sections[course]
                    
                    self.promotion_log.append({
                        "agent_id": promoted_id,
                        "course": course,
                        "section_id": section.section_id,
                        "type": "waitlist_promotion",
                    })
                    promotions += 1
        
        return promotions


def run_ttc_aftermarket(
    agents: List[Agent],
    delta_hours: float = 24.0,
    use_waitlist_integration: bool = False,
) -> Tuple[object, Dict]:
    """
    Run the TTC aftermarket after Serial Dictatorship.
    
    Args:
        agents: List of agents (post-enrollment)
        delta_hours: Proximity restriction in hours
        use_waitlist_integration: If True, use WaitlistIntegratedTTC
    
    Returns the TTC instance and results dict.
    """
    if use_waitlist_integration:
        print(f"Running Waitlist-Integrated TTC (δ = {delta_hours} hours)...")
        ttc = WaitlistIntegratedTTC(
            agents=agents,
            delta_hours=delta_hours,
            max_swaps_per_agent=1,
        )
        results = ttc.run()
        
        print(f"Results:")
        print(f"  Swaps: {results['total_swaps']}")
        print(f"  Chains: {results['total_chains']}")
        print(f"  Promotions: {results['total_promotions']}")
        print(f"  Total utility gain: {results['total_utility_gain']:.2f}")
        
        return ttc, results
    else:
        print(f"Running TTC Aftermarket (δ = {delta_hours} hours)...")
        ttc = TTCAlgorithm(
            agents=agents,
            delta_hours=delta_hours,
            max_swaps_per_agent=1,
        )
        results = ttc.run_all_courses()
        
        print(f"Results:")
        print(f"  Cycles found: {results['total_cycles']}")
        print(f"  Swaps executed: {results['total_swaps']}")
        print(f"  Utility gain: {results['total_utility_gain']:.2f}")
        print(f"  Courses with swaps: {results['courses_with_swaps']}")
        
        return ttc, results
