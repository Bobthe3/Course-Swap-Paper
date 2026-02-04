"""
Virtual student agents for the simulation.

Each agent has:
- An archetype (determines course preferences)
- Arrival time (from enrollment velocity distribution)
- Utility function over sections
- Current enrollment state

UPDATED: Uses full meeting pattern conflict detection.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Set
from archetypes import Archetype, ARCHETYPES, get_archetype_by_name
from courses import Section, CourseRegistry, get_registry


@dataclass
class Agent:
    """A virtual student agent."""
    agent_id: str
    archetype: Archetype
    arrival_time: float  # Hours after enrollment opens
    noise_factor: float  # Individual variance (epsilon)
    instructor_sensitivity: float = 0.5  # How much agent cares about instructor quality (0-1)
    instructor_noise_seed: int = 0  # Seed for individual instructor quality perception
    
    # Enrollment state
    enrolled_sections: Dict[str, str] = field(default_factory=dict)  # course -> section_id
    waitlisted_sections: Dict[str, str] = field(default_factory=dict)  # course -> section_id (waitlisted)
    preferences: Dict[str, List[str]] = field(default_factory=dict)  # course -> ranked section_ids
    
    @property
    def priority_score(self) -> float:
        """Enrollment priority (higher = earlier access)."""
        # Base priority from archetype (seniors higher)
        # Inverted arrival time (earlier = higher priority)
        return self.archetype.priority_boost - (self.arrival_time / 1000)
    
    def get_enrolled_sections(self) -> List[Section]:
        """Get list of Section objects the agent is enrolled in."""
        registry = get_registry()
        sections = []
        for section_id in self.enrolled_sections.values():
            section = registry.sections.get(section_id)
            if section:
                sections.append(section)
        return sections
    
    def has_conflict_with(self, section: Section) -> bool:
        """Check if enrolling in this section would create a schedule conflict."""
        for enrolled_section in self.get_enrolled_sections():
            if enrolled_section.section_id == section.section_id:
                continue  # Don't compare with self
            if section.course == enrolled_section.course:
                continue  # Same course (different section) - that's a swap, not conflict
            if section.conflicts_with(enrolled_section):
                return True
        return False
    
    def compute_utility(self, section: Section, check_conflicts: bool = True) -> float:
        """
        Compute utility for a section.
        
        U(section) = W_req + W_time + W_instructor - W_conflict + epsilon
        
        Where:
        - W_req = 1.0 if required, 0.5 if elective, 0.0 otherwise
        - W_time = time-of-day preference (personal, not just fill rate)
        - W_instructor = instructor quality weighted by student's sensitivity
        - W_conflict = 2.0 if section conflicts with existing enrollments
        - epsilon = individual noise
        """
        # Requirement weight
        w_req = 0.0
        course = section.course
        if any(course.startswith(req) for req in self.archetype.required_courses):
            w_req = 1.0
        elif any(course.startswith(elec) for elec in self.archetype.elective_courses):
            w_req = 0.5
        
        # Personal time preference based on archetype
        # This creates heterogeneous preferences that enable swaps
        hour = section.start_hour
        if self.archetype.time_preference == "morning":
            # Prefer 8-11am, dislike afternoon/evening
            if 8 <= hour < 11:
                w_time = 1.0
            elif 11 <= hour < 14:
                w_time = 0.5
            else:
                w_time = 0.2
        elif self.archetype.time_preference == "afternoon":
            # Prefer 12-16, dislike early morning
            if 12 <= hour < 16:
                w_time = 1.0
            elif 10 <= hour < 12 or 16 <= hour < 18:
                w_time = 0.5
            else:
                w_time = 0.2
        elif self.archetype.time_preference == "evening":
            # Prefer 16-20
            if 16 <= hour < 20:
                w_time = 1.0
            elif 14 <= hour < 16:
                w_time = 0.5
            else:
                w_time = 0.2
        else:  # flexible
            # Slight preference for mid-day, use actual fill-rate utility
            w_time = section.time_utility * 0.5 + 0.5
        
        # Instructor quality preference
        # Each student has their own perception of instructor quality
        # (simulating word-of-mouth, personal experiences, different learning styles)
        # Use a hash of agent_id + section_id to create consistent but individual perception
        import hashlib
        perception_seed = int(hashlib.md5(f"{self.agent_id}_{section.section_id}".encode()).hexdigest()[:8], 16)
        perception_noise = ((perception_seed % 1000) / 1000 - 0.5) * 0.6  # +/- 0.3 variation
        perceived_quality = max(0, min(1, section.instructor_quality + perception_noise))
        
        # Scale by instructor sensitivity (0-1): some students care a lot, others don't
        # instructor_quality is 0-1, scaled to contribute up to 1.2 utility points
        # This makes instructor potentially MORE important than time for some students
        # creating the heterogeneity needed for swaps
        w_instructor = perceived_quality * self.instructor_sensitivity * 1.2
        
        # Check for schedule conflicts with existing enrollments
        w_conflict = 0.0
        if check_conflicts and self.has_conflict_with(section):
            w_conflict = 2.0  # Heavy penalty for conflicts
        
        # Add individual noise
        utility = w_req + w_time + w_instructor - w_conflict + self.noise_factor
        return max(0, utility)  # Ensure non-negative
    
    def get_preferred_courses(self) -> List[str]:
        """Get list of courses this agent wants, in priority order."""
        registry = get_registry()
        courses = []
        
        # Required courses first
        for req in self.archetype.required_courses:
            matching = registry.find_matching_courses(req)
            courses.extend(matching)
        
        # Then electives
        for elec in self.archetype.elective_courses:
            matching = registry.find_matching_courses(elec)
            courses.extend(matching)
        
        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for c in courses:
            if c not in seen:
                seen.add(c)
                unique.append(c)
        
        return unique
    
    def rank_sections(self, course: str, exclude_conflicts: bool = True) -> List[str]:
        """
        Rank sections for a course by utility.
        
        Args:
            course: Course to rank sections for
            exclude_conflicts: If True, exclude sections that conflict with current schedule
        """
        registry = get_registry()
        sections = registry.get_sections_for_course(course)
        
        # Compute utilities
        section_utils = []
        for s in sections:
            util = self.compute_utility(s, check_conflicts=exclude_conflicts)
            # If excluding conflicts and this conflicts, give it very low utility
            if exclude_conflicts and self.has_conflict_with(s):
                util = -10  # Will be sorted to bottom
            section_utils.append((s.section_id, util))
        
        section_utils.sort(key=lambda x: -x[1])  # Descending by utility
        
        # Filter out negative utilities if excluding conflicts
        if exclude_conflicts:
            section_utils = [(sid, u) for sid, u in section_utils if u >= 0]
        
        return [sid for sid, _ in section_utils]
    
    def build_preferences(self, exclude_conflicts: bool = False):
        """
        Build preference rankings for all desired courses.
        
        Args:
            exclude_conflicts: If True, exclude sections that would conflict
                              (Note: at preference build time, we don't know schedule yet)
        """
        for course in self.get_preferred_courses():
            self.preferences[course] = self.rank_sections(course, exclude_conflicts=exclude_conflicts)
    
    def rebuild_preferences_with_conflicts(self):
        """Rebuild preferences excluding sections that conflict with current enrollments."""
        for course in self.get_preferred_courses():
            if course not in self.enrolled_sections:  # Only for courses not yet enrolled
                self.preferences[course] = self.rank_sections(course, exclude_conflicts=True)
    
    def get_current_utility(self) -> float:
        """Compute total utility from current enrollments."""
        registry = get_registry()
        total = 0.0
        for course, section_id in self.enrolled_sections.items():
            section = registry.sections.get(section_id)
            if section:
                total += self.compute_utility(section, check_conflicts=False)  # Don't penalize existing
        return total
    
    def is_enrolled_in(self, course: str) -> bool:
        """Check if enrolled in any section of a course."""
        return course in self.enrolled_sections
    
    def is_waitlisted_for(self, course: str) -> bool:
        """Check if waitlisted for any section of a course."""
        return course in self.waitlisted_sections
    
    def would_prefer_swap(self, current_section: Section, target_section: Section) -> bool:
        """Check if agent prefers target section over current."""
        return self.compute_utility(target_section) > self.compute_utility(current_section)
    
    def get_non_conflicting_sections(self, course: str) -> List[Section]:
        """Get sections for a course that don't conflict with current schedule."""
        registry = get_registry()
        sections = registry.get_sections_for_course(course)
        return [s for s in sections if not self.has_conflict_with(s)]


class AgentGenerator:
    """Generates a population of virtual student agents."""
    
    def __init__(self, n_agents: int = 10000, seed: int = 42):
        self.n_agents = n_agents
        self.rng = np.random.default_rng(seed)
    
    def generate(self) -> List[Agent]:
        """Generate the full agent population."""
        agents = []
        agent_id = 0
        
        for archetype in ARCHETYPES:
            n_type = int(self.n_agents * archetype.population_pct)
            
            for _ in range(n_type):
                # Generate instructor sensitivity with variance
                # Some students care a lot (1.0), others don't care (0.0)
                # Beta distribution creates natural diversity
                instructor_sensitivity = self.rng.beta(2, 2)
                
                agent = Agent(
                    agent_id=f"agent_{agent_id:05d}",
                    archetype=archetype,
                    arrival_time=self._sample_arrival_time(),
                    noise_factor=self.rng.normal(0, 0.1),
                    instructor_sensitivity=instructor_sensitivity,
                    instructor_noise_seed=self.rng.integers(0, 1000000),
                )
                agent.build_preferences()
                agents.append(agent)
                agent_id += 1
        
        # Sort by arrival time for serial processing
        agents.sort(key=lambda a: a.arrival_time)
        
        return agents
    
    def _sample_arrival_time(self) -> float:
        """
        Sample arrival time from enrollment velocity distribution.
        
        Uses inverse CDF of exponential: t = -ln(1-U) / λ
        where U ~ Uniform(0,1) and λ is median enrollment rate.
        """
        registry = get_registry()
        
        # Get median lambda from velocity data
        valid = registry.velocity_data[
            (registry.velocity_data["lambda"] > 1e-5) & 
            (registry.velocity_data["lambda"] < 4.9) &
            (registry.velocity_data["r_squared"] > 0.5)
        ]
        median_lambda = valid["lambda"].median() if len(valid) > 0 else 0.01
        
        # Sample from exponential distribution
        # Scale to cover enrollment window (~336 hours = 14 days)
        u = self.rng.uniform(0, 1)
        t = -np.log(1 - u * 0.99) / median_lambda  # 0.99 to avoid infinity
        
        # Clip to enrollment window
        return min(t, 336)
