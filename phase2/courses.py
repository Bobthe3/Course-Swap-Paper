"""
Course and Section models for the simulation.

Loads course data from Phase 1 outputs and creates enrollable sections.
Uses REAL schedule times from UCSD schedule TSV files.

UPDATED: Full meeting pattern conflict modeling with day/time overlap detection.
"""

import os
import json
import re
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple

# Path to Phase 1 data
PHASE1_DATA = os.path.join(os.path.dirname(__file__), "..", "phase1", "data")


@dataclass
class MeetingTime:
    """Represents a single meeting time for a section (e.g., lecture or discussion)."""
    meeting_type: str  # LE, DI, LA, SE, etc.
    days: Set[str]  # {"M", "Tu", "W", "Th", "F", "Sa", "Su"}
    start_hour: int
    start_minute: int
    end_hour: int
    end_minute: int
    
    @property
    def start_minutes(self) -> int:
        """Start time in minutes from midnight."""
        return self.start_hour * 60 + self.start_minute
    
    @property
    def end_minutes(self) -> int:
        """End time in minutes from midnight."""
        return self.end_hour * 60 + self.end_minute
    
    def overlaps(self, other: "MeetingTime") -> bool:
        """Check if two meeting times conflict (same day + overlapping time)."""
        # First check if any day overlaps
        if not (self.days & other.days):
            return False
        
        # Then check if time ranges overlap
        # Two ranges [a,b] and [c,d] overlap if NOT (b <= c OR d <= a)
        return not (self.end_minutes <= other.start_minutes or 
                    other.end_minutes <= self.start_minutes)
    
    def __repr__(self) -> str:
        days_str = "".join(sorted(self.days, key=lambda d: 
            ["M", "Tu", "W", "Th", "F", "Sa", "Su"].index(d) if d in ["M", "Tu", "W", "Th", "F", "Sa", "Su"] else 99))
        return f"{self.meeting_type}:{days_str} {self.start_hour}:{self.start_minute:02d}-{self.end_hour}:{self.end_minute:02d}"


def parse_days(days_str: str) -> Set[str]:
    """Parse day string like 'MWF' or 'TuTh' into set of day codes."""
    days = set()
    i = 0
    while i < len(days_str):
        # Check for two-character day codes first
        if i + 1 < len(days_str):
            two_char = days_str[i:i+2]
            if two_char in ("Tu", "Th", "Sa", "Su"):
                days.add(two_char)
                i += 2
                continue
        # Single character day
        if days_str[i] in "MTWF":
            if days_str[i] == "T":
                # Standalone T usually means Tuesday
                days.add("Tu")
            else:
                days.add(days_str[i])
            i += 1
        else:
            i += 1
    return days


def parse_time(time_str: str) -> Tuple[int, int]:
    """Parse time string like '10:00' or '14:30' into (hour, minute)."""
    try:
        parts = time_str.strip().split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        return hour, minute
    except (ValueError, IndexError):
        return None, None


def parse_meetings(meetings_str: str) -> List[MeetingTime]:
    """
    Parse meetings string from schedule TSV.
    
    Format: "LE,MWF,8:00 - 8:50,YORK 2722|DI,W,14:00 - 14:50,HSS 1128A"
    
    Returns list of MeetingTime objects.
    """
    if not meetings_str or pd.isna(meetings_str):
        return []
    
    meeting_times = []
    
    # Split by | to get different meeting components
    parts = meetings_str.split("|")
    
    for part in parts:
        # Split by comma
        fields = [f.strip() for f in part.split(",")]
        if len(fields) < 3:
            continue
        
        meeting_type = fields[0]  # LE, DI, LA, etc.
        
        # Skip special types
        if meeting_type in ("FI", "MI", "RE", "IN", "IT", "OT", "PR"):
            continue  # Finals, midterms, review, independent study, etc.
        
        days_str = fields[1]
        if days_str == "N/A" or not days_str:
            continue
        
        # Parse time range (e.g., "10:00 - 11:20")
        time_range = fields[2] if len(fields) > 2 else ""
        if " - " not in time_range:
            continue
        
        try:
            start_str, end_str = time_range.split(" - ")
            start_hour, start_min = parse_time(start_str)
            end_hour, end_min = parse_time(end_str)
            
            if start_hour is None or end_hour is None:
                continue
            
            # Skip placeholder times
            if start_hour == 0 and end_hour == 0:
                continue
            
            days = parse_days(days_str)
            if not days:
                continue
            
            meeting_times.append(MeetingTime(
                meeting_type=meeting_type,
                days=days,
                start_hour=start_hour,
                start_minute=start_min,
                end_hour=end_hour,
                end_minute=end_min,
            ))
        except (ValueError, IndexError):
            continue
    
    return meeting_times


@dataclass
class Section:
    """A single course section that students can enroll in."""
    section_id: str  # Unique identifier (e.g., "CSE 101_A")
    course: str  # Course name (e.g., "CSE 101")
    section_code: str  # Section letter/number (e.g., "A")
    capacity: int  # Total seats
    start_hour: int  # Primary hour of day (8-22) for time preference
    time_utility: float  # Desirability weight from Phase 1
    lambda_rate: float  # Enrollment velocity from Phase 1
    meeting_times: List[MeetingTime] = field(default_factory=list)  # Full meeting schedule
    
    # Instructor information (for preference diversity)
    instructor: str = ""  # Instructor name
    instructor_quality: float = 0.5  # Quality score 0.0-1.0 (perceived/RMP-like)
    
    # Runtime state
    enrolled: List[str] = field(default_factory=list)  # List of agent IDs
    waitlist: List[str] = field(default_factory=list)  # FIFO waitlist
    
    @property
    def available_seats(self) -> int:
        return max(0, self.capacity - len(self.enrolled))
    
    @property
    def is_full(self) -> bool:
        return self.available_seats == 0
    
    @property
    def fill_rate(self) -> float:
        return len(self.enrolled) / self.capacity if self.capacity > 0 else 0
    
    def conflicts_with(self, other: "Section") -> bool:
        """Check if this section has a time conflict with another section."""
        if not self.meeting_times or not other.meeting_times:
            # Fall back to simple hour comparison if no meeting data
            return self.start_hour == other.start_hour
        
        for mt1 in self.meeting_times:
            for mt2 in other.meeting_times:
                if mt1.overlaps(mt2):
                    return True
        return False
    
    def enroll(self, agent_id: str) -> bool:
        """Attempt to enroll an agent. Returns True if successful."""
        if self.is_full:
            return False
        if agent_id in self.enrolled:
            return False  # Already enrolled
        self.enrolled.append(agent_id)
        # Remove from waitlist if present
        if agent_id in self.waitlist:
            self.waitlist.remove(agent_id)
        return True
    
    def add_to_waitlist(self, agent_id: str):
        """Add agent to waitlist."""
        if agent_id not in self.waitlist and agent_id not in self.enrolled:
            self.waitlist.append(agent_id)
    
    def drop(self, agent_id: str) -> bool:
        """Drop an agent from the section."""
        if agent_id in self.enrolled:
            self.enrolled.remove(agent_id)
            return True
        return False
    
    def remove_from_waitlist(self, agent_id: str) -> bool:
        """Remove agent from waitlist."""
        if agent_id in self.waitlist:
            self.waitlist.remove(agent_id)
            return True
        return False
    
    def promote_from_waitlist(self) -> Optional[str]:
        """Promote the first waitlisted student to enrolled. Returns agent_id or None."""
        if self.is_full or not self.waitlist:
            return None
        agent_id = self.waitlist.pop(0)
        self.enrolled.append(agent_id)
        return agent_id
    
    def reset(self):
        """Reset enrollment state for a new simulation run."""
        self.enrolled = []
        self.waitlist = []


class CourseRegistry:
    """Registry of all courses and sections available for enrollment."""
    
    def __init__(self, term: str = "FA24"):
        self.term = term
        self.sections: Dict[str, Section] = {}
        self.courses: Dict[str, List[str]] = {}  # course -> list of section_ids
        self.time_utility: Dict[int, float] = {}  # hour -> utility
        self.velocity_data: pd.DataFrame = None
        self.schedule_data: pd.DataFrame = None  # Full schedule TSV data
        self.meeting_times_map: Dict[str, List[MeetingTime]] = {}  # section_id -> meeting times
    
    def load_from_phase1(self):
        """Load course/section data from Phase 1 outputs."""
        self._load_time_utility()
        self._load_velocity_data()
        self._load_schedule_data()  # Load full schedule with meeting times
        self._create_sections()
    
    def _load_time_utility(self):
        """Load time-of-day desirability index."""
        path = os.path.join(PHASE1_DATA, "time_utility_index.json")
        with open(path) as f:
            data = json.load(f)
        
        for hour in range(7, 23):
            entry = data.get(str(hour), {})
            self.time_utility[hour] = entry.get("utility", 0.0)
    
    def _load_velocity_data(self):
        """Load enrollment velocity curve."""
        path = os.path.join(PHASE1_DATA, "enrollment_velocity_curve.csv")
        self.velocity_data = pd.read_csv(path)
    
    def _load_schedule_data(self):
        """Load full schedule TSV with meeting times."""
        tsv_path = os.path.join(PHASE1_DATA, f"schedule_{self.term}.tsv")
        if not os.path.exists(tsv_path):
            print(f"Warning: Schedule TSV not found for {self.term}")
            return
        
        try:
            self.schedule_data = pd.read_csv(tsv_path, sep='\t')
            
            # Parse meeting times for each section
            meetings_parsed = 0
            for _, row in self.schedule_data.iterrows():
                course = row['subj_course_id']
                section_code = row['sec_code']
                meetings_str = row.get('meetings', '')
                
                if pd.isna(meetings_str) or not meetings_str:
                    continue
                
                meeting_times = parse_meetings(meetings_str)
                if meeting_times:
                    # Store with multiple key formats for matching
                    section_id = f"{course}_{section_code}"
                    self.meeting_times_map[section_id] = meeting_times
                    
                    # Also store simplified version (A00 -> A)
                    if len(section_code) >= 1:
                        if len(section_code) == 3 and section_code[0].isalpha() and section_code[1:].isdigit():
                            simple_id = f"{course}_{section_code[0]}"
                            if simple_id not in self.meeting_times_map:
                                self.meeting_times_map[simple_id] = meeting_times
                    
                    meetings_parsed += 1
            
            print(f"Parsed meeting times for {meetings_parsed} sections from {self.term}")
        except Exception as e:
            print(f"Warning: Error loading schedule TSV: {e}")
    
    def _get_primary_start_hour(self, meeting_times: List[MeetingTime]) -> Optional[int]:
        """Get the primary (lecture) start hour from meeting times."""
        # Prefer lecture times
        for mt in meeting_times:
            if mt.meeting_type == "LE":
                return mt.start_hour
        # Fall back to first meeting
        if meeting_times:
            return meeting_times[0].start_hour
        return None
    
    def _create_sections(self):
        """Create Section objects from velocity data, using real schedule times."""
        # Get median lambda for sections without good fits
        valid_lambdas = self.velocity_data[
            (self.velocity_data["lambda"] > 1e-5) & 
            (self.velocity_data["lambda"] < 4.9) &
            (self.velocity_data["r_squared"] > 0.5)
        ]["lambda"]
        median_lambda = valid_lambdas.median() if len(valid_lambdas) > 0 else 0.01
        
        real_meetings_used = 0
        synthetic_times_used = 0
        
        # RNG for instructor quality (seeded for reproducibility)
        rng = np.random.default_rng(42)
        
        # Track instructor quality per course to create diversity within courses
        course_instructor_idx = {}
        
        for _, row in self.velocity_data.iterrows():
            course = row["course"]
            section_code = row["section"]
            section_id = f"{course}_{section_code}"
            
            # Try to get real meeting times
            meeting_times = self.meeting_times_map.get(section_id, [])
            
            if meeting_times:
                start_hour = self._get_primary_start_hour(meeting_times)
                if start_hour is None:
                    start_hour = self._infer_start_hour(course)
                    synthetic_times_used += 1
                else:
                    real_meetings_used += 1
            else:
                start_hour = self._infer_start_hour(course)
                synthetic_times_used += 1
                meeting_times = []  # Empty, will use hour-based comparison
            
            # Use fitted lambda or median if poor fit
            if row["r_squared"] > 0.5 and 1e-5 < row["lambda"] < 4.9:
                lambda_rate = row["lambda"]
            else:
                lambda_rate = median_lambda
            
            # Generate instructor quality with significant variance
            # Different sections of same course have different instructors with different quality
            # Quality follows beta distribution (most are average, some excellent, some poor)
            instructor_quality = rng.beta(2, 2)  # Centers around 0.5 with variance
            
            # Generate instructor name (synthetic but deterministic)
            if course not in course_instructor_idx:
                course_instructor_idx[course] = 0
            instructor_idx = course_instructor_idx[course]
            course_instructor_idx[course] += 1
            instructor_name = f"Prof_{course.replace(' ', '_')}_{chr(65 + instructor_idx % 26)}"
            
            section = Section(
                section_id=section_id,
                course=course,
                section_code=section_code,
                capacity=int(row["total_seats"]),
                start_hour=start_hour,
                time_utility=self.time_utility.get(start_hour, 0.5),
                lambda_rate=lambda_rate,
                meeting_times=meeting_times,
                instructor=instructor_name,
                instructor_quality=instructor_quality,
            )
            
            self.sections[section_id] = section
            
            if course not in self.courses:
                self.courses[course] = []
            self.courses[course].append(section_id)
        
        print(f"Created {len(self.sections)} sections: {real_meetings_used} with real meetings, {synthetic_times_used} synthetic")
    
    def _infer_start_hour(self, course: str) -> int:
        """
        Infer start hour with UNIFORM distribution across 8am-5pm.
        """
        hours = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17]
        
        if not hasattr(self, '_section_hour_counter'):
            self._section_hour_counter = {}
        
        if course not in self._section_hour_counter:
            self._section_hour_counter[course] = hash(course) % len(hours)
        
        hour_idx = self._section_hour_counter[course] % len(hours)
        self._section_hour_counter[course] += 3
        
        return hours[hour_idx]
    
    def get_sections_for_course(self, course: str) -> List[Section]:
        """Get all sections for a course."""
        section_ids = self.courses.get(course, [])
        return [self.sections[sid] for sid in section_ids]
    
    def get_available_sections(self, course: str) -> List[Section]:
        """Get sections with available seats."""
        return [s for s in self.get_sections_for_course(course) if not s.is_full]
    
    def find_matching_courses(self, prefix: str) -> List[str]:
        """Find courses matching a prefix (e.g., 'CSE 1' matches CSE 101, CSE 110)."""
        return [c for c in self.courses.keys() if c.startswith(prefix)]
    
    def reset_all(self):
        """Reset all sections for a new simulation run."""
        for section in self.sections.values():
            section.reset()
    
    def get_statistics(self) -> Dict:
        """Get aggregate statistics about current enrollment state."""
        total_enrolled = sum(len(s.enrolled) for s in self.sections.values())
        total_waitlisted = sum(len(s.waitlist) for s in self.sections.values())
        total_capacity = sum(s.capacity for s in self.sections.values())
        full_sections = sum(1 for s in self.sections.values() if s.is_full)
        
        return {
            "total_sections": len(self.sections),
            "total_capacity": total_capacity,
            "total_enrolled": total_enrolled,
            "total_waitlisted": total_waitlisted,
            "full_sections": full_sections,
            "fill_rate": total_enrolled / total_capacity if total_capacity > 0 else 0,
        }
    
    def get_waitlist_statistics(self) -> Dict:
        """Get statistics about waitlists."""
        sections_with_waitlist = sum(1 for s in self.sections.values() if s.waitlist)
        total_waitlisted = sum(len(s.waitlist) for s in self.sections.values())
        max_waitlist = max((len(s.waitlist) for s in self.sections.values()), default=0)
        
        return {
            "sections_with_waitlist": sections_with_waitlist,
            "total_waitlisted": total_waitlisted,
            "max_waitlist_size": max_waitlist,
        }


# Global registry (singleton pattern)
_registry = None
_registry_term = None

def get_registry(term: str = "FA24") -> CourseRegistry:
    """Get or create the global course registry for a specific term."""
    global _registry, _registry_term
    if _registry is None or _registry_term != term:
        _registry = CourseRegistry(term=term)
        _registry.load_from_phase1()
        _registry_term = term
    return _registry


def reset_registry(reload: bool = False, term: str = None):
    """Reset the global registry.
    
    Args:
        reload: If True, completely reload from Phase 1 data (picks up code changes)
        term: If provided with reload=True, load data for this term
    """
    global _registry, _registry_term
    if _registry is not None:
        if reload:
            _registry = None  # Force full reload
            _registry_term = None
            if term:
                get_registry(term)  # Reload with specified term
        else:
            _registry.reset_all()
