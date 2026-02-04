"""
Serial Dictatorship enrollment simulation.

This is the baseline (State 0) simulation that models the current
UCSD enrollment system where students enroll in priority order.

UPDATED: Respects schedule conflicts - skips sections that would create conflicts.
"""

from typing import List, Dict, Tuple, Optional
from agents import Agent, AgentGenerator
from courses import Section, get_registry, reset_registry


class SerialDictatorshipSimulator:
    """
    Simulates the current enrollment system.
    
    Students arrive in order of their enrollment priority and greedily
    select the highest-utility available section for each course,
    respecting schedule conflicts.
    """
    
    def __init__(self, agents: List[Agent] = None, max_courses_per_agent: int = 4):
        self.agents = agents
        self.max_courses_per_agent = max_courses_per_agent
        self.enrollment_log: List[Dict] = []
        self.conflict_skips = 0  # Count of sections skipped due to conflicts
    
    def run(self) -> Dict:
        """
        Run the Serial Dictatorship simulation.
        
        Returns dict with:
        - total_enrollments: number of successful enrollments
        - total_waitlisted: number added to waitlists
        - agent_utilities: dict of agent_id -> utility
        - statistics: aggregate enrollment stats
        """
        registry = get_registry()
        reset_registry()
        self.enrollment_log = []
        self.conflict_skips = 0
        
        # Sort agents by priority (higher priority first)
        sorted_agents = sorted(self.agents, key=lambda a: -a.priority_score)
        
        total_enrollments = 0
        total_waitlisted = 0
        agent_utilities = {}
        
        for agent in sorted_agents:
            # Get courses this agent wants
            desired_courses = agent.get_preferred_courses()[:self.max_courses_per_agent]
            
            for course in desired_courses:
                if agent.is_enrolled_in(course):
                    continue  # Already enrolled
                
                # Get ranked sections, but re-rank to exclude conflicts with current schedule
                non_conflicting = agent.get_non_conflicting_sections(course)
                if not non_conflicting:
                    # All sections conflict - can't take this course
                    self.conflict_skips += 1
                    continue
                
                # Sort non-conflicting sections by utility
                ranked_sections = sorted(
                    non_conflicting,
                    key=lambda s: -agent.compute_utility(s, check_conflicts=False)
                )
                
                # Try to enroll in highest-utility available section
                enrolled = False
                for section in ranked_sections:
                    if section.enroll(agent.agent_id):
                        agent.enrolled_sections[course] = section.section_id
                        total_enrollments += 1
                        enrolled = True
                        
                        self.enrollment_log.append({
                            "agent_id": agent.agent_id,
                            "course": course,
                            "section_id": section.section_id,
                            "utility": agent.compute_utility(section, check_conflicts=False),
                            "action": "enrolled",
                        })
                        break
                
                # If no seats, add to waitlist of top choice
                if not enrolled and ranked_sections:
                    top_section = ranked_sections[0]
                    top_section.add_to_waitlist(agent.agent_id)
                    agent.waitlisted_sections[course] = top_section.section_id
                    total_waitlisted += 1
                    
                    self.enrollment_log.append({
                        "agent_id": agent.agent_id,
                        "course": course,
                        "section_id": top_section.section_id,
                        "utility": 0,
                        "action": "waitlisted",
                    })
            
            # Record final utility
            agent_utilities[agent.agent_id] = agent.get_current_utility()
        
        return {
            "total_enrollments": total_enrollments,
            "total_waitlisted": total_waitlisted,
            "conflict_skips": self.conflict_skips,
            "agent_utilities": agent_utilities,
            "statistics": registry.get_statistics(),
            "waitlist_statistics": registry.get_waitlist_statistics(),
            "mean_utility": sum(agent_utilities.values()) / len(agent_utilities) if agent_utilities else 0,
        }
    
    def get_dissatisfied_agents(self, threshold: float = 0.8) -> List[Tuple[Agent, str, str]]:
        """
        Identify agents who would benefit from a swap.
        
        Returns list of (agent, course, current_section_id) tuples for agents
        enrolled in suboptimal sections.
        """
        registry = get_registry()
        dissatisfied = []
        
        for agent in self.agents:
            for course, section_id in agent.enrolled_sections.items():
                current_section = registry.sections.get(section_id)
                if not current_section:
                    continue
                
                # Check if there's a preferred section they couldn't get
                ranked = agent.preferences.get(course, [])
                if not ranked:
                    continue
                
                current_rank = ranked.index(section_id) if section_id in ranked else len(ranked)
                
                # If not in top choice, potentially dissatisfied
                if current_rank > 0:
                    current_util = agent.compute_utility(current_section, check_conflicts=False)
                    top_section = registry.sections.get(ranked[0])
                    if top_section:
                        top_util = agent.compute_utility(top_section, check_conflicts=False)
                        if top_util > current_util * threshold:
                            dissatisfied.append((agent, course, section_id))
        
        return dissatisfied
    
    def get_waitlisted_agents(self) -> List[Tuple[Agent, str, str]]:
        """
        Get all agents on waitlists.
        
        Returns list of (agent, course, waitlisted_section_id) tuples.
        """
        waitlisted = []
        for agent in self.agents:
            for course, section_id in agent.waitlisted_sections.items():
                waitlisted.append((agent, course, section_id))
        return waitlisted
    
    def get_enrollment_by_section(self) -> Dict[str, List[str]]:
        """Get mapping of section_id -> list of enrolled agent_ids."""
        registry = get_registry()
        result = {}
        for section_id, section in registry.sections.items():
            result[section_id] = list(section.enrolled)
        return result
    
    def get_agents_by_id(self) -> Dict[str, Agent]:
        """Get mapping of agent_id -> Agent."""
        return {a.agent_id: a for a in self.agents}


def run_baseline_simulation(n_agents: int = 10000, seed: int = 42) -> Tuple[SerialDictatorshipSimulator, Dict]:
    """
    Run a complete baseline simulation.
    
    Returns the simulator instance and results dict.
    """
    print(f"Generating {n_agents} agents...")
    generator = AgentGenerator(n_agents=n_agents, seed=seed)
    agents = generator.generate()
    
    print(f"Running Serial Dictatorship simulation...")
    simulator = SerialDictatorshipSimulator(agents=agents)
    results = simulator.run()
    
    print(f"Results:")
    print(f"  Total enrollments: {results['total_enrollments']}")
    print(f"  Total waitlisted: {results['total_waitlisted']}")
    print(f"  Conflict skips: {results['conflict_skips']}")
    print(f"  Mean utility: {results['mean_utility']:.3f}")
    print(f"  Fill rate: {results['statistics']['fill_rate']:.1%}")
    
    return simulator, results


if __name__ == "__main__":
    simulator, results = run_baseline_simulation()
    
    # Show some dissatisfied agents
    dissatisfied = simulator.get_dissatisfied_agents()
    print(f"\nDissatisfied agents (would benefit from swap): {len(dissatisfied)}")
    
    # Show waitlist stats
    waitlisted = simulator.get_waitlisted_agents()
    print(f"Agents on waitlists: {len(waitlisted)}")
