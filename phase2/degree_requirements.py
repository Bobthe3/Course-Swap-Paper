"""
Real UCSD Degree Requirements by Major.

Based on official UCSD catalog requirements (2025-2026).
This provides realistic course progressions for simulation.

Sources:
- https://catalog.ucsd.edu/curric/BIOL-ug.html
- https://catalog.ucsd.edu/curric/ECON-ug.html
- https://catalog.ucsd.edu/curric/COGS-ug.html
- https://cse.ucsd.edu/undergraduate/bs-computer-science
"""

from dataclasses import dataclass, field
from typing import List, Dict, Set

# =============================================================================
# COMPUTER SCIENCE BS (CS26)
# =============================================================================
CS_LOWER_DIV = {
    "year_1": {
        "fall": ["CSE 11", "MATH 20A"],
        "winter": ["CSE 12", "CSE 20", "MATH 20B"],
        "spring": ["CSE 21", "CSE 29", "MATH 20C"],
    },
    "year_2": {
        "fall": ["CSE 30", "CSE 100", "MATH 18"],
        "winter": ["CSE 101", "CSE 110"],
        "spring": [],  # Electives begin
    },
}

CS_UPPER_DIV_CORE = [
    "CSE 100", "CSE 101", "CSE 110",  # Already in year 2
]

CS_SYSTEMS_ELECTIVES = [
    "CSE 120", "CSE 123", "CSE 124", "CSE 130", "CSE 131",
    "CSE 132A", "CSE 132B", "CSE 134B", "CSE 135", "CSE 138",
    "CSE 139", "CSE 140", "CSE 141", "CSE 142", "CSE 143",
]

CS_THEORY_ELECTIVES = [
    "CSE 105", "CSE 106", "CSE 107", "CSE 127",
    "MATH 170A", "MATH 170B", "MATH 171A", "MATH 187A",
]

CS_APPLICATIONS_ELECTIVES = [
    "CSE 150A", "CSE 150B", "CSE 151A", "CSE 151B", "CSE 152A", "CSE 152B",
    "CSE 156", "CSE 158R", "CSE 160", "CSE 163", "CSE 164", "CSE 166",
    "CSE 167", "CSE 168", "CSE 169", "COGS 108", "COGS 118A", "COGS 118B",
]

# =============================================================================
# BIOLOGY (General Biology BS)
# =============================================================================
BIO_LOWER_DIV = {
    "year_1": {
        "fall": ["BILD 1", "CHEM 6A", "MATH 10A"],
        "winter": ["BILD 2", "CHEM 6B", "MATH 10B"],
        "spring": ["BILD 3", "CHEM 6C", "CHEM 7L", "MATH 11"],
    },
    "year_2": {
        "fall": ["BILD 4", "CHEM 40A", "PHYS 1A"],
        "winter": ["BILD 5", "CHEM 40B", "PHYS 1B"],
        "spring": ["PHYS 1C"],
    },
}

BIO_UPPER_DIV_CORE = [
    "BIBC 100",  # or BIBC 102 - Biochemistry
    "BICD 100",  # Genetics
    "BIMM 100",  # Molecular Biology
    "BIPN 100",  # Human Physiology I
]

BIO_ELECTIVES = [
    "BIBC 102", "BIBC 103", "BIBC 120",
    "BICD 100", "BICD 101", "BICD 102", "BICD 110", "BICD 130", "BICD 140",
    "BIEB 102", "BIEB 150",
    "BIMM 100", "BIMM 101", "BIMM 110", "BIMM 112", "BIMM 114", "BIMM 118",
    "BIMM 120", "BIMM 121", "BIMM 122", "BIMM 134",
    "BIPN 100", "BIPN 102", "BIPN 105", "BIPN 108", "BIPN 120", "BIPN 140",
]

# =============================================================================
# ECONOMICS BS
# =============================================================================
ECON_LOWER_DIV = {
    "year_1": {
        "fall": ["ECON 1", "MATH 10A"],
        "winter": ["ECON 3", "MATH 10B"],
        "spring": ["ECON 5", "MATH 10C"],
    },
    "year_2": {
        "fall": ["ECON 100A", "ECON 120A"],
        "winter": ["ECON 100B", "ECON 120B"],
        "spring": ["ECON 100C", "ECON 120C"],
    },
}

ECON_UPPER_DIV_CORE = [
    "ECON 100A", "ECON 100B", "ECON 100C",  # Microeconomics
    "ECON 110A", "ECON 110B",  # Macroeconomics
    "ECON 120A", "ECON 120B", "ECON 120C",  # Econometrics
]

ECON_ADVANCED_ELECTIVES = [
    "ECON 101", "ECON 103", "ECON 105", "ECON 109", "ECON 111",
    "ECON 112", "ECON 113", "ECON 117", "ECON 121", "ECON 122",
    "ECON 171", "ECON 172A", "ECON 172B", "ECON 173A", "ECON 173B",
    "ECON 174", "ECON 176", "ECON 178",
]

# =============================================================================
# COGNITIVE SCIENCE BS
# =============================================================================
COGS_LOWER_DIV = {
    "year_1": {
        "fall": ["COGS 10", "MATH 10A"],  # or DSGN 1
        "winter": ["COGS 1", "MATH 10B"],
        "spring": ["COGS 13", "MATH 18"],
    },
    "year_2": {
        "fall": ["COGS 17", "COGS 14A"],
        "winter": ["COGS 18", "COGS 14B"],  # or CSE 8A/11
        "spring": [],
    },
}

COGS_UPPER_DIV_CORE = [
    "COGS 100",  # Distributed Cognition
    "COGS 101A", "COGS 101B", "COGS 101C",  # Fundamental Cognitive Phenomena
    "COGS 107A", "COGS 107B", "COGS 107C",  # Cognitive Neuroscience
    "COGS 108",  # Computation
]

COGS_ELECTIVES = [
    "COGS 102A", "COGS 102B", "COGS 102C",
    "COGS 108", "COGS 109",
    "COGS 115", "COGS 118A", "COGS 118B", "COGS 118C", "COGS 118D",
    "COGS 119", "COGS 120", "COGS 121", "COGS 123", "COGS 124",
    "COGS 140", "COGS 150", "COGS 151", "COGS 152", "COGS 153",
    "COGS 160", "COGS 163", "COGS 164", "COGS 170", "COGS 171",
    "COGS 180", "COGS 181", "COGS 185", "COGS 187A", "COGS 187B",
]

# =============================================================================
# DATA SCIENCE BS (DS25)
# =============================================================================
DSC_LOWER_DIV = {
    "year_1": {
        "fall": ["DSC 10", "MATH 20A"],
        "winter": ["DSC 20", "MATH 20B"],
        "spring": ["DSC 30", "MATH 20C"],
    },
    "year_2": {
        "fall": ["DSC 40A", "MATH 18"],
        "winter": ["DSC 40B", "DSC 80"],
        "spring": ["DSC 100"],
    },
}

DSC_UPPER_DIV_CORE = [
    "DSC 80", "DSC 100", "DSC 102", "DSC 140A", "DSC 140B",
]

DSC_ELECTIVES = [
    "DSC 102", "DSC 106", "DSC 120", "DSC 140A", "DSC 140B",
    "DSC 148", "DSC 155", "DSC 167", "DSC 180A", "DSC 180B",
    "COGS 108", "COGS 118A", "CSE 151A", "CSE 158R",
]

# =============================================================================
# MATH BS
# =============================================================================
MATH_LOWER_DIV = {
    "year_1": {
        "fall": ["MATH 20A"],
        "winter": ["MATH 20B", "MATH 18"],
        "spring": ["MATH 20C"],
    },
    "year_2": {
        "fall": ["MATH 20D", "MATH 109"],
        "winter": ["MATH 140A"],
        "spring": ["MATH 140B"],
    },
}

MATH_UPPER_DIV_CORE = [
    "MATH 109", "MATH 140A", "MATH 140B",
    "MATH 100A", "MATH 100B", "MATH 100C",
]

MATH_ELECTIVES = [
    "MATH 102", "MATH 103A", "MATH 103B",
    "MATH 120A", "MATH 120B",
    "MATH 130", "MATH 140C",
    "MATH 142A", "MATH 142B",
    "MATH 154", "MATH 155A", "MATH 155B",
    "MATH 170A", "MATH 170B", "MATH 171A", "MATH 171B",
    "MATH 180A", "MATH 180B", "MATH 181A", "MATH 181B",
    "MATH 183", "MATH 184", "MATH 185", "MATH 187A", "MATH 189",
]

# =============================================================================
# PSYCHOLOGY BS
# =============================================================================
PSYC_LOWER_DIV = {
    "year_1": {
        "fall": ["PSYC 1"],
        "winter": ["PSYC 60"],  # Statistics
        "spring": [],
    },
    "year_2": {
        "fall": ["PSYC 70"],  # Research Methods
        "winter": [],
        "spring": [],
    },
}

PSYC_UPPER_DIV_CORE = [
    "PSYC 100", "PSYC 101", "PSYC 102", "PSYC 104", "PSYC 105", "PSYC 106",
]

PSYC_ELECTIVES = [
    "PSYC 102", "PSYC 104", "PSYC 105", "PSYC 106", "PSYC 108",
    "PSYC 110", "PSYC 111", "PSYC 114", "PSYC 116", "PSYC 117",
    "PSYC 120", "PSYC 121", "PSYC 122", "PSYC 123", "PSYC 124",
    "PSYC 132", "PSYC 133", "PSYC 134", "PSYC 140", "PSYC 150",
    "PSYC 159", "PSYC 160", "PSYC 168", "PSYC 169", "PSYC 170",
    "PSYC 171", "PSYC 179", "PSYC 181", "PSYC 182", "PSYC 188",
]

# =============================================================================
# BIOCHEMISTRY/CHEMISTRY BS
# =============================================================================
CHEM_LOWER_DIV = {
    "year_1": {
        "fall": ["CHEM 6A", "MATH 20A"],
        "winter": ["CHEM 6B", "MATH 20B"],
        "spring": ["CHEM 6C", "CHEM 7L", "MATH 20C"],
    },
    "year_2": {
        "fall": ["CHEM 40A", "PHYS 2A"],
        "winter": ["CHEM 40B", "PHYS 2B"],
        "spring": ["CHEM 40C", "PHYS 2C"],
    },
}

CHEM_UPPER_DIV_CORE = [
    "CHEM 100A", "CHEM 100B", "CHEM 105A", "CHEM 105B",
    "CHEM 114A", "CHEM 114B", "CHEM 114C",
]

CHEM_ELECTIVES = [
    "CHEM 100A", "CHEM 100B", "CHEM 100C",
    "CHEM 105A", "CHEM 105B",
    "CHEM 114A", "CHEM 114B", "CHEM 114C",
    "CHEM 115", "CHEM 116", "CHEM 120A", "CHEM 120B",
    "CHEM 126", "CHEM 127", "CHEM 130", "CHEM 131",
    "CHEM 140A", "CHEM 140B", "CHEM 140C",
    "CHEM 143A", "CHEM 143B", "CHEM 143C", "CHEM 143D",
]

# =============================================================================
# MECHANICAL ENGINEERING BS
# =============================================================================
MAE_LOWER_DIV = {
    "year_1": {
        "fall": ["MAE 2", "MATH 20A", "PHYS 2A"],
        "winter": ["MAE 3", "MATH 20B", "PHYS 2B"],
        "spring": ["MAE 8", "MATH 20C", "PHYS 2C"],
    },
    "year_2": {
        "fall": ["MAE 11", "MAE 20", "MATH 20D"],
        "winter": ["MAE 21", "MATH 18"],
        "spring": ["MAE 30A", "MATH 20E"],
    },
}

MAE_UPPER_DIV_CORE = [
    "MAE 101A", "MAE 101B", "MAE 101C",
    "MAE 105", "MAE 107", "MAE 110A", "MAE 110B",
    "MAE 130A", "MAE 130B", "MAE 131A", "MAE 131B",
    "MAE 143A", "MAE 143B",
]

# =============================================================================
# ELECTRICAL ENGINEERING BS
# =============================================================================
ECE_LOWER_DIV = {
    "year_1": {
        "fall": ["MATH 20A", "PHYS 2A"],
        "winter": ["MATH 20B", "PHYS 2B", "ECE 5"],
        "spring": ["MATH 20C", "PHYS 2C"],
    },
    "year_2": {
        "fall": ["ECE 15", "MATH 20D", "MATH 18"],
        "winter": ["ECE 25", "ECE 30"],
        "spring": ["ECE 35", "ECE 45"],
    },
}

ECE_UPPER_DIV_CORE = [
    "ECE 100", "ECE 101", "ECE 102", "ECE 103",
    "ECE 107", "ECE 109", "ECE 111",
]

# =============================================================================
# POLITICAL SCIENCE BA
# =============================================================================
POLI_LOWER_DIV = {
    "year_1": {
        "fall": ["POLI 10"],  # American Politics
        "winter": ["POLI 11"],  # Comparative Politics
        "spring": ["POLI 12"],  # International Relations
    },
    "year_2": {
        "fall": ["POLI 13"],  # Political Philosophy
        "winter": ["POLI 30"],  # Political Inquiry
        "spring": [],
    },
}

POLI_UPPER_DIV = [
    "POLI 100A", "POLI 100B", "POLI 100C", "POLI 100D",
    "POLI 100H", "POLI 100J", "POLI 100K", "POLI 100N", "POLI 100O",
    "POLI 101", "POLI 102", "POLI 103", "POLI 104",
    "POLI 110AA", "POLI 110AB", "POLI 110AC", "POLI 110AD",
    "POLI 120A", "POLI 120B", "POLI 120C", "POLI 120D",
]

# =============================================================================
# COMMUNICATION BA
# =============================================================================
COMM_LOWER_DIV = {
    "year_1": {
        "fall": ["COMM 10"],  # Intro to Communication
        "winter": [],
        "spring": [],
    },
    "year_2": {
        "fall": ["COMM 100A"],  # Communication Theory
        "winter": ["COMM 100B"],  # Communication Research Methods
        "spring": [],
    },
}

COMM_UPPER_DIV = [
    "COMM 100A", "COMM 100B", "COMM 101", "COMM 102",
    "COMM 103", "COMM 104", "COMM 106", "COMM 108",
    "COMM 110", "COMM 111", "COMM 114", "COMM 116",
    "COMM 120", "COMM 121", "COMM 122", "COMM 124",
    "COMM 130", "COMM 131", "COMM 132", "COMM 135",
]

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

@dataclass
class MajorRequirements:
    """Structured requirements for a major."""
    name: str
    code: str
    population_pct: float  # Estimated % of undergraduate population
    lower_div: Dict[str, Dict[str, List[str]]]
    upper_div_core: List[str]
    electives: List[str]
    time_preference: str = "flexible"


# Major registry with population estimates
MAJORS = {
    "CS": MajorRequirements(
        name="Computer Science",
        code="CS26",
        population_pct=0.12,  # ~12% of undergrads (largest engineering)
        lower_div=CS_LOWER_DIV,
        upper_div_core=CS_UPPER_DIV_CORE,
        electives=CS_SYSTEMS_ELECTIVES + CS_THEORY_ELECTIVES + CS_APPLICATIONS_ELECTIVES,
        time_preference="afternoon",
    ),
    "BIO": MajorRequirements(
        name="General Biology",
        code="BI34",
        population_pct=0.10,  # ~10% (includes all bio tracks)
        lower_div=BIO_LOWER_DIV,
        upper_div_core=BIO_UPPER_DIV_CORE,
        electives=BIO_ELECTIVES,
        time_preference="morning",
    ),
    "ECON": MajorRequirements(
        name="Economics",
        code="EC27",
        population_pct=0.08,  # ~8%
        lower_div=ECON_LOWER_DIV,
        upper_div_core=ECON_UPPER_DIV_CORE,
        electives=ECON_ADVANCED_ELECTIVES,
        time_preference="afternoon",
    ),
    "COGS": MajorRequirements(
        name="Cognitive Science",
        code="CG25",
        population_pct=0.06,  # ~6%
        lower_div=COGS_LOWER_DIV,
        upper_div_core=COGS_UPPER_DIV_CORE,
        electives=COGS_ELECTIVES,
        time_preference="afternoon",
    ),
    "DSC": MajorRequirements(
        name="Data Science",
        code="DS25",
        population_pct=0.05,  # ~5% (fast growing)
        lower_div=DSC_LOWER_DIV,
        upper_div_core=DSC_UPPER_DIV_CORE,
        electives=DSC_ELECTIVES,
        time_preference="afternoon",
    ),
    "MATH": MajorRequirements(
        name="Mathematics",
        code="MA27",
        population_pct=0.03,  # ~3%
        lower_div=MATH_LOWER_DIV,
        upper_div_core=MATH_UPPER_DIV_CORE,
        electives=MATH_ELECTIVES,
        time_preference="morning",
    ),
    "PSYC": MajorRequirements(
        name="Psychology",
        code="PS27",
        population_pct=0.05,  # ~5%
        lower_div=PSYC_LOWER_DIV,
        upper_div_core=PSYC_UPPER_DIV_CORE,
        electives=PSYC_ELECTIVES,
        time_preference="afternoon",
    ),
    "CHEM": MajorRequirements(
        name="Chemistry/Biochemistry",
        code="CH25",
        population_pct=0.04,  # ~4%
        lower_div=CHEM_LOWER_DIV,
        upper_div_core=CHEM_UPPER_DIV_CORE,
        electives=CHEM_ELECTIVES,
        time_preference="morning",
    ),
    "MAE": MajorRequirements(
        name="Mechanical Engineering",
        code="MC25",
        population_pct=0.04,  # ~4%
        lower_div=MAE_LOWER_DIV,
        upper_div_core=MAE_UPPER_DIV_CORE,
        electives=[],  # Use core list
        time_preference="morning",
    ),
    "ECE": MajorRequirements(
        name="Electrical Engineering",
        code="EC26",
        population_pct=0.04,  # ~4%
        lower_div=ECE_LOWER_DIV,
        upper_div_core=ECE_UPPER_DIV_CORE,
        electives=[],
        time_preference="morning",
    ),
    "POLI": MajorRequirements(
        name="Political Science",
        code="PO27",
        population_pct=0.04,  # ~4%
        lower_div=POLI_LOWER_DIV,
        upper_div_core=POLI_UPPER_DIV,
        electives=POLI_UPPER_DIV,
        time_preference="afternoon",
    ),
    "COMM": MajorRequirements(
        name="Communication",
        code="CM26",
        population_pct=0.03,  # ~3%
        lower_div=COMM_LOWER_DIV,
        upper_div_core=COMM_UPPER_DIV,
        electives=COMM_UPPER_DIV,
        time_preference="afternoon",
    ),
}


def get_courses_for_year(major: str, year: int) -> List[str]:
    """
    Get all courses a student in this major typically takes in a given year.
    
    Args:
        major: Major code (e.g., "CS", "BIO", "ECON")
        year: Year of study (1-4)
    
    Returns:
        List of course codes for that year
    """
    if major not in MAJORS:
        return []
    
    req = MAJORS[major]
    courses = []
    
    if year == 1:
        if "year_1" in req.lower_div:
            for quarter in ["fall", "winter", "spring"]:
                courses.extend(req.lower_div["year_1"].get(quarter, []))
    elif year == 2:
        if "year_2" in req.lower_div:
            for quarter in ["fall", "winter", "spring"]:
                courses.extend(req.lower_div["year_2"].get(quarter, []))
    elif year == 3:
        # Upper div core courses typically in year 3
        courses.extend(req.upper_div_core[:len(req.upper_div_core)//2])
    elif year == 4:
        # Remaining core + electives in year 4
        courses.extend(req.upper_div_core[len(req.upper_div_core)//2:])
        # Add some electives
        if req.electives:
            courses.extend(req.electives[:4])
    
    return courses


def get_all_required_courses(major: str) -> Set[str]:
    """Get all required courses for a major (lower + upper div core)."""
    if major not in MAJORS:
        return set()
    
    req = MAJORS[major]
    courses = set()
    
    # Lower div
    for year_data in req.lower_div.values():
        for quarter_courses in year_data.values():
            courses.update(quarter_courses)
    
    # Upper div core
    courses.update(req.upper_div_core)
    
    return courses


def get_high_demand_courses() -> Dict[str, float]:
    """
    Identify courses with high enrollment demand based on how many majors require them.
    
    Returns:
        Dict of course -> demand score (0-1)
    """
    course_demand = {}
    
    for major_code, major in MAJORS.items():
        weight = major.population_pct
        all_courses = get_all_required_courses(major_code)
        for course in all_courses:
            if course not in course_demand:
                course_demand[course] = 0.0
            course_demand[course] += weight
    
    # Normalize to 0-1
    if course_demand:
        max_demand = max(course_demand.values())
        for course in course_demand:
            course_demand[course] /= max_demand
    
    return course_demand


def print_summary():
    """Print summary of major requirements."""
    print("\nUCSD MAJOR REQUIREMENTS SUMMARY")
    print("=" * 70)
    print(f"{'Major':<25} {'Code':<8} {'Pop %':>6} {'Lower Div':>10} {'Upper Div':>10}")
    print("-" * 70)
    
    for code, major in MAJORS.items():
        lower_count = sum(
            len(courses) 
            for year in major.lower_div.values() 
            for courses in year.values()
        )
        upper_count = len(major.upper_div_core)
        print(f"{major.name:<25} {major.code:<8} {major.population_pct:>5.1%} {lower_count:>10} {upper_count:>10}")
    
    print("-" * 70)
    total_pop = sum(m.population_pct for m in MAJORS.values())
    print(f"{'TOTAL':<25} {'':<8} {total_pop:>5.1%}")
    
    # High demand courses
    print("\n\nHIGH DEMAND COURSES (required by multiple majors):")
    print("-" * 50)
    demand = get_high_demand_courses()
    top_courses = sorted(demand.items(), key=lambda x: x[1], reverse=True)[:20]
    for course, score in top_courses:
        print(f"  {course:<15} demand score: {score:.2f}")


if __name__ == "__main__":
    print_summary()
