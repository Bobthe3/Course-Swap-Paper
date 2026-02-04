"""
Realistic student archetype definitions for UCSD simulation.

UPDATED: Uses real UCSD degree requirements from degree_requirements.py
to create year-specific archetypes that reflect actual course progressions.

Based on:
1. UCSD undergraduate population ~33,000
2. Major distribution from UC institutional research
3. Actual course sequences from UCSD catalog (2025-2026)
4. Year-by-year progression through major requirements
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple
import random

# Import real degree requirements
from degree_requirements import (
    MAJORS, get_courses_for_year, get_all_required_courses
)


@dataclass
class Archetype:
    """Defines a student archetype cluster."""
    name: str
    population_pct: float  # Fraction of total student population
    required_courses: List[str]  # Courses required for this major cluster
    elective_courses: List[str]  # Common electives for this cluster
    time_preference: str  # "morning", "afternoon", "evening", "flexible"
    priority_boost: float = 0.0  # Enrollment priority modifier (seniors higher)
    year_distribution: Dict[str, float] = field(default_factory=dict)


def generate_archetypes_from_requirements() -> List[Archetype]:
    """
    Generate realistic archetypes from actual UCSD degree requirements.
    
    Creates separate archetypes for each major/year combination to
    reflect realistic course competition patterns.
    """
    archetypes = []
    
    # Year-based priority boosts (seniors get priority)
    year_priority = {
        1: -0.20,  # Freshman - lowest priority
        2: -0.10,  # Sophomore
        3: 0.10,   # Junior
        4: 0.20,   # Senior - highest priority
    }
    
    # Year distribution within each major (slightly more freshmen due to attrition)
    year_dist = {
        1: 0.28,  # Freshman
        2: 0.26,  # Sophomore
        3: 0.24,  # Junior
        4: 0.22,  # Senior
    }
    
    for major_code, major in MAJORS.items():
        # Create archetype for each year
        for year in [1, 2, 3, 4]:
            year_name = {1: "Freshman", 2: "Sophomore", 3: "Junior", 4: "Senior"}[year]
            
            # Get courses for this major/year
            required = get_courses_for_year(major_code, year)
            
            # Electives depend on year (more for upper-division)
            if year <= 2:
                electives = []  # Lower-div focuses on requirements
            else:
                electives = major.electives[:8] if major.electives else []
            
            # Calculate population percentage for this archetype
            # major.population_pct is % of all undergrads in this major
            # year_dist[year] is % of major students in this year
            pop_pct = major.population_pct * year_dist[year]
            
            archetype = Archetype(
                name=f"{major.name} {year_name}",
                population_pct=pop_pct,
                required_courses=required,
                elective_courses=electives,
                time_preference=major.time_preference,
                priority_boost=year_priority[year],
                year_distribution={year_name.lower(): 1.0},
            )
            
            archetypes.append(archetype)
    
    # Add GE/Undeclared students (~32% of population not covered by declared majors)
    # These students take a mix of GE courses
    ge_courses = [
        # College writing sequences
        "WCWP 10A", "WCWP 10B", "CAT 1", "CAT 2", "CAT 3",
        "DOC 1", "DOC 2", "MMW 11", "MMW 12", "MMW 13", "MMW 14",
        # Common GE courses
        "BILD 1", "BILD 3", "CHEM 6A", "PHYS 1A",
        "POLI 10", "ECON 1", "PSYC 1", "COGS 1",
        "HUM 1", "HUM 2", "HUM 3", "HUM 4", "HUM 5",
        "VIS 1", "MUS 1", "MUS 15",
        "LIGN 101", "PHIL 10", "PHIL 12", "PHIL 15",
    ]
    
    # Undeclared/GE by year
    undeclared_pop = 0.10  # 10% undeclared (shrinks each year)
    for year in [1, 2]:
        year_name = {1: "Freshman", 2: "Sophomore"}[year]
        pop = undeclared_pop * (0.7 if year == 1 else 0.3)  # Most are freshmen
        
        archetypes.append(Archetype(
            name=f"Undeclared {year_name}",
            population_pct=pop,
            required_courses=ge_courses[:10],
            elective_courses=ge_courses[10:],
            time_preference="flexible",
            priority_boost=year_priority[year],
            year_distribution={year_name.lower(): 1.0},
        ))
    
    # GE-focused students in other majors (taking DEI, humanities, etc.)
    archetypes.append(Archetype(
        name="GE Focus Upper",
        population_pct=0.05,
        required_courses=ge_courses[8:],  # GE humanities
        elective_courses=[],
        time_preference="afternoon",
        priority_boost=0.0,
        year_distribution={"junior": 0.5, "senior": 0.5},
    ))
    
    # Minor-seeking students (taking courses outside major)
    minor_courses = [
        # Common minors: Business, Data Science, CS
        "MGT 103", "MGT 110", "MGT 164",
        "DSC 10", "DSC 20", "DSC 80",
        "CSE 11", "CSE 12", "CSE 30",
        "ECON 1", "ECON 100A", "ECON 100B",
    ]
    
    archetypes.append(Archetype(
        name="Minor Seekers",
        population_pct=0.04,
        required_courses=minor_courses,
        elective_courses=[],
        time_preference="flexible",
        priority_boost=0.0,
        year_distribution={"sophomore": 0.3, "junior": 0.4, "senior": 0.3},
    ))
    
    return archetypes


# Generate archetypes on import
ARCHETYPES = generate_archetypes_from_requirements()


def get_archetype_distribution() -> Dict[str, float]:
    """Return archetype name -> population percentage mapping."""
    return {a.name: a.population_pct for a in ARCHETYPES}


def get_archetype_by_name(name: str) -> Archetype:
    """Look up archetype by name."""
    for a in ARCHETYPES:
        if a.name == name:
            return a
    raise ValueError(f"Unknown archetype: {name}")


def validate_archetypes():
    """Ensure population percentages sum to approximately 1.0."""
    total = sum(a.population_pct for a in ARCHETYPES)
    if abs(total - 1.0) > 0.05:
        print(f"Warning: Archetype populations sum to {total:.2%}, expected ~100%")
        # Normalize if needed
        if total > 0:
            for a in ARCHETYPES:
                a.population_pct /= total
            print(f"Normalized to 100%")
    else:
        print(f"Validated {len(ARCHETYPES)} archetypes, total population: {total:.2%}")


def print_summary():
    """Print summary of archetypes."""
    print("\nUCSD STUDENT ARCHETYPE DISTRIBUTION (Real Requirements)")
    print("=" * 80)
    print(f"{'Archetype':<30} {'%':>6} {'Est. Count':>12} {'Time Pref':>12} {'Priority':>10} {'Courses':>8}")
    print("-" * 80)
    
    # Group by major
    by_major = {}
    for a in ARCHETYPES:
        # Extract major name (everything before year)
        parts = a.name.rsplit(' ', 1)
        major = parts[0] if len(parts) > 1 and parts[1] in ['Freshman', 'Sophomore', 'Junior', 'Senior'] else a.name
        if major not in by_major:
            by_major[major] = []
        by_major[major].append(a)
    
    # Print grouped
    for major, archetypes in sorted(by_major.items()):
        for a in sorted(archetypes, key=lambda x: x.name):
            count = int(a.population_pct * 33000)
            course_count = len(a.required_courses) + len(a.elective_courses)
            print(f"{a.name:<30} {a.population_pct:>5.1%} {count:>12,} {a.time_preference:>12} {a.priority_boost:>+10.2f} {course_count:>8}")
    
    print("-" * 80)
    total = sum(a.population_pct for a in ARCHETYPES)
    print(f"{'TOTAL':<30} {total:>5.1%} {33000:>12,}")
    print(f"\nTotal archetypes: {len(ARCHETYPES)}")
    
    # Show high-contention courses (courses required by multiple archetypes)
    print("\n\nHIGH CONTENTION COURSES (required by multiple archetypes):")
    print("-" * 50)
    course_archetypes = {}
    for a in ARCHETYPES:
        for c in a.required_courses:
            if c not in course_archetypes:
                course_archetypes[c] = []
            course_archetypes[c].append(a.name)
    
    # Sort by number of archetypes requiring it
    top_courses = sorted(course_archetypes.items(), key=lambda x: len(x[1]), reverse=True)[:15]
    for course, archs in top_courses:
        total_pop = sum(get_archetype_by_name(a).population_pct for a in archs)
        print(f"  {course:<15} required by {len(archs):>2} archetypes ({total_pop:>5.1%} of students)")


# Validate on import
validate_archetypes()

if __name__ == "__main__":
    print_summary()
