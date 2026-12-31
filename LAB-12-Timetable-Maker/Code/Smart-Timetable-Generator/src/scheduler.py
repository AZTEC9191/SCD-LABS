"""Scheduling engine and hard-constraint validator."""

import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

from .course import Course
from .instructor import Instructor
from .classroom import Classroom
from .timetable import ScheduleEntry, Timetable


class SchedulerError(Exception):
    """Raised when a timetable cannot be generated with the given constraints."""


class Scheduler:
    """Validates scheduling constraints and generates dynamic conflict-free timetables."""

    def __init__(
        self,
        courses: List[Course],
        instructors: Dict[str, Instructor],
        classrooms: Dict[str, Classroom],
        days: Optional[List[str]] = None,
        time_slots: Optional[List[str]] = None,
    ) -> None:
        self.courses: List[Course] = list(courses)
        self.instructors: Dict[str, Instructor] = dict(instructors)
        self.classrooms: Dict[str, Classroom] = dict(classrooms)
        self.days: List[str] = list(days or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        self.time_slots: List[str] = list(
            time_slots or ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-13:00"]
        )

    @classmethod
    def from_json(cls, filepath: str | Path) -> "Scheduler":
        data = json.loads(Path(filepath).read_text(encoding="utf-8"))
        courses = [Course.from_dict(c) for c in data.get("courses", [])]
        instructors = {
            item["instructor_id"]: Instructor.from_dict(item)
            for item in data.get("instructors", [])
        }
        classrooms = {
            item["room_number"]: Classroom.from_dict(item)
            for item in data.get("classrooms", [])
        }
        return cls(
            courses=courses,
            instructors=instructors,
            classrooms=classrooms,
            days=data.get("days"),
            time_slots=data.get("time_slots"),
        )

    def to_data_dict(self) -> Dict[str, Any]:
        sections_map: Dict[str, int] = {}
        for c in self.courses:
            sections_map[c.section] = max(sections_map.get(c.section, 0), c.section_size)
        return {
            "days": self.days,
            "time_slots": self.time_slots,
            "sections": [
                {"section_id": sid, "size": size} for sid, size in sections_map.items()
            ],
            "instructors": [ins.to_dict() for ins in self.instructors.values()],
            "classrooms": [room.to_dict() for room in self.classrooms.values()],
            "courses": [course.to_dict() for course in self.courses],
        }

    def validate_entry(
        self,
        entry: ScheduleEntry,
        timetable: Timetable,
        ignore_entry_id: Optional[str] = None,
    ) -> Tuple[bool, List[str]]:
        """Validate a single ScheduleEntry against all 6 hard scheduling constraints."""
        errors: List[str] = []

        # Slot validity
        if entry.day not in timetable.days:
            errors.append(f"Invalid day '{entry.day}'.")
        if entry.time_slot not in timetable.time_slots:
            errors.append(f"Invalid time slot '{entry.time_slot}'.")

        # 1. Instructor existence & availability
        instructor = self.instructors.get(entry.instructor_id)
        if instructor is None:
            errors.append(f"Unknown instructor ID '{entry.instructor_id}'.")
        elif not instructor.is_available(entry.day, entry.time_slot):
            errors.append(
                f"Availability conflict: {instructor.name} ({instructor.instructor_id}) "
                f"is not available on {entry.day} {entry.time_slot}."
            )

        # 2. Room existence, capacity, and room type
        room = self.classrooms.get(entry.room_number)
        if room is None:
            errors.append(f"Unknown classroom '{entry.room_number}'.")
        else:
            if room.capacity < entry.section_size:
                errors.append(
                    f"Capacity conflict: {room.room_number} holds {room.capacity}, "
                    f"but section {entry.section} needs {entry.section_size} seats."
                )
            if entry.is_lab and room.room_type != "Lab":
                errors.append(
                    f"Room type conflict: {entry.course_code} Lab requires a Lab room, "
                    f"but {room.room_number} is a {room.room_type} room."
                )

        # 3-5. Time-slot overlaps against existing entries
        for other in timetable.entries:
            if ignore_entry_id and other.entry_id == ignore_entry_id:
                continue
            if other.entry_id == entry.entry_id:
                continue
            if other.day != entry.day or other.time_slot != entry.time_slot:
                continue

            if other.instructor_id == entry.instructor_id:
                inst_name = instructor.name if instructor else entry.instructor_id
                errors.append(
                    f"Instructor conflict: {inst_name} is already teaching "
                    f"{other.label} ({other.section}) on {entry.day} {entry.time_slot}."
                )
            if other.room_number == entry.room_number:
                errors.append(
                    f"Room conflict: {entry.room_number} is already booked for "
                    f"{other.label} ({other.section}) on {entry.day} {entry.time_slot}."
                )
            if other.section == entry.section:
                errors.append(
                    f"Section conflict: {entry.section} already has "
                    f"{other.label} in {other.room_number} on {entry.day} {entry.time_slot}."
                )

        return (len(errors) == 0, errors)

    def find_conflicts(self, timetable: Timetable) -> List[str]:
        """Return all conflicts across the entire timetable."""
        all_errors: List[str] = []
        seen = set()
        for entry in timetable.entries:
            _, errors = self.validate_entry(entry, timetable, ignore_entry_id=entry.entry_id)
            for err in errors:
                # Deduplicate symmetric pairwise conflicts
                key = err.strip()
                if key not in seen:
                    seen.add(key)
                    all_errors.append(err)
        return all_errors

    def apply_edit(
        self,
        timetable: Timetable,
        entry_id: str,
        day: Optional[str] = None,
        time_slot: Optional[str] = None,
        room_number: Optional[str] = None,
        instructor_id: Optional[str] = None,
    ) -> Tuple[bool, List[str]]:
        """Validate and apply an edit to an existing entry without corrupting on failure."""
        target = timetable.get_entry(entry_id)
        if target is None:
            return False, [f"Entry '{entry_id}' not found."]

        candidate = ScheduleEntry(
            entry_id=target.entry_id,
            course_code=target.course_code,
            title=target.title,
            session_type=target.session_type,
            instructor_id=instructor_id or target.instructor_id,
            room_number=room_number or target.room_number,
            section=target.section,
            day=day or target.day,
            time_slot=time_slot or target.time_slot,
            section_size=target.section_size,
        )

        is_valid, errors = self.validate_entry(candidate, timetable, ignore_entry_id=entry_id)
        if not is_valid:
            return False, errors

        target.day = candidate.day
        target.time_slot = candidate.time_slot
        target.room_number = candidate.room_number
        target.instructor_id = candidate.instructor_id
        return True, []

    def generate_timetable(
        self,
        randomize: bool = False,
        seed: Optional[int] = None,
        max_steps: int = 20000,
    ) -> Timetable:
        """Generate a valid weekly timetable using backtracking over available slots."""
        rng = random.Random(seed) if randomize else None
        timetable = Timetable(days=list(self.days), time_slots=list(self.time_slots))

        # Build session tasks: lab sessions first (hardest to place), then larger sections.
        tasks: List[Tuple[Course, str]] = []
        for course in self.courses:
            for _ in range(course.lab_sessions):
                tasks.append((course, "Lab"))
            for _ in range(course.theory_sessions):
                tasks.append((course, "Theory"))

        if rng:
            rng.shuffle(tasks)
        tasks.sort(key=lambda t: (0 if t[1] == "Lab" else 1, -t[0].section_size))

        # Track usage sets for fast conflict checks during backtracking.
        used_instructor = set()
        used_room = set()
        used_section = set()
        steps = 0

        # Precompute suitable rooms per task.
        def suitable_rooms(course: Course, session_type: str) -> List[Classroom]:
            requires_lab = session_type == "Lab"
            rooms = [
                r
                for r in self.classrooms.values()
                if r.is_suitable(course.section_size, requires_lab)
            ]
            if not requires_lab:
                # Prefer lecture rooms before lab rooms for theory classes.
                rooms.sort(key=lambda r: (0 if r.room_type == "Lecture" else 1, r.capacity))
            else:
                rooms.sort(key=lambda r: r.capacity)
            if rng:
                rng.shuffle(rooms)
                if not requires_lab:
                    rooms.sort(key=lambda r: (0 if r.room_type == "Lecture" else 1))
            return rooms

        all_slots = [(d, s) for d in self.days for s in self.time_slots]

        # Precompute preferred spread so same course doesn't pile into one day if avoidable.
        course_day_counts: Dict[Tuple[str, str, str], int] = {}

        def backtrack(idx: int) -> bool:
            nonlocal steps
            steps += 1
            if steps > max_steps:
                return False
            if idx == len(tasks):
                return True

            course, session_type = tasks[idx]
            instructor = self.instructors.get(course.instructor_id)
            if instructor is None:
                return False

            rooms = suitable_rooms(course, session_type)
            if not rooms:
                return False

            candidate_slots = list(all_slots)
            if rng:
                rng.shuffle(candidate_slots)
            # Prefer days that don't already have this same course+section
            candidate_slots.sort(
                key=lambda ds: course_day_counts.get((course.course_code, course.section, ds[0]), 0)
            )

            for day, slot in candidate_slots:
                if not instructor.is_available(day, slot):
                    continue
                if (course.instructor_id, day, slot) in used_instructor:
                    continue
                if (course.section, day, slot) in used_section:
                    continue

                for room in rooms:
                    if (room.room_number, day, slot) in used_room:
                        continue

                    entry = ScheduleEntry(
                        course_code=course.course_code,
                        title=course.title,
                        session_type=session_type,
                        instructor_id=course.instructor_id,
                        room_number=room.room_number,
                        section=course.section,
                        day=day,
                        time_slot=slot,
                        section_size=course.section_size,
                    )

                    timetable.add_entry(entry)
                    used_instructor.add((course.instructor_id, day, slot))
                    used_room.add((room.room_number, day, slot))
                    used_section.add((course.section, day, slot))
                    cd_key = (course.course_code, course.section, day)
                    course_day_counts[cd_key] = course_day_counts.get(cd_key, 0) + 1

                    if backtrack(idx + 1):
                        return True

                    # Undo
                    timetable.entries.pop()
                    used_instructor.remove((course.instructor_id, day, slot))
                    used_room.remove((room.room_number, day, slot))
                    used_section.remove((course.section, day, slot))
                    course_day_counts[cd_key] -= 1

            return False

        if not backtrack(0):
            raise SchedulerError(
                "Could not generate a conflict-free timetable with the current courses, "
                "instructor availability, rooms, and time slots."
            )

        return timetable
