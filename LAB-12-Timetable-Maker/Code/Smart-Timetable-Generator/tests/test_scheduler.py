"""Unit tests for Scheduler generation and hard-constraint validation."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.scheduler import Scheduler
from src.timetable import ScheduleEntry, Timetable


SAMPLE_DATA = PROJECT_ROOT / "data" / "sample_data.json"


class TestScheduler(unittest.TestCase):
    def setUp(self) -> None:
        self.scheduler = Scheduler.from_json(SAMPLE_DATA)

    def test_generate_valid_timetable(self) -> None:
        """1. A valid conflict-free timetable is generated from sample data."""
        tt = self.scheduler.generate_timetable()
        expected_sessions = sum(c.total_sessions for c in self.scheduler.courses)
        self.assertEqual(len(tt.entries), expected_sessions)
        conflicts = self.scheduler.find_conflicts(tt)
        self.assertEqual(conflicts, [])

    def test_instructor_overlap_rejected(self) -> None:
        """2. The same instructor cannot be assigned to overlapping classes."""
        tt = Timetable(days=self.scheduler.days, time_slots=self.scheduler.time_slots)
        first = ScheduleEntry(
            course_code="SCD",
            title="Software Construction & Development",
            session_type="Theory",
            instructor_id="INS-01",
            room_number="R-101",
            section="SE-A",
            day="Monday",
            time_slot="09:00-10:00",
            section_size=40,
        )
        second = ScheduleEntry(
            course_code="DB",
            title="Database Systems",
            session_type="Theory",
            instructor_id="INS-01",
            room_number="R-102",
            section="SE-B",
            day="Monday",
            time_slot="09:00-10:00",
            section_size=35,
        )
        tt.add_entry(first)
        ok, errors = self.scheduler.validate_entry(second, tt)
        self.assertFalse(ok)
        self.assertTrue(any("Instructor conflict" in e for e in errors))

    def test_room_overlap_rejected(self) -> None:
        """3. The same classroom cannot host overlapping classes."""
        tt = Timetable(days=self.scheduler.days, time_slots=self.scheduler.time_slots)
        first = ScheduleEntry(
            course_code="SCD",
            title="Software Construction & Development",
            session_type="Theory",
            instructor_id="INS-01",
            room_number="R-101",
            section="SE-A",
            day="Monday",
            time_slot="10:00-11:00",
            section_size=40,
        )
        second = ScheduleEntry(
            course_code="SPM",
            title="Software Project Management",
            session_type="Theory",
            instructor_id="INS-03",
            room_number="R-101",
            section="SE-B",
            day="Monday",
            time_slot="10:00-11:00",
            section_size=35,
        )
        tt.add_entry(first)
        ok, errors = self.scheduler.validate_entry(second, tt)
        self.assertFalse(ok)
        self.assertTrue(any("Room conflict" in e for e in errors))

    def test_section_overlap_rejected(self) -> None:
        """4. A student section cannot attend overlapping classes."""
        tt = Timetable(days=self.scheduler.days, time_slots=self.scheduler.time_slots)
        first = ScheduleEntry(
            course_code="SCD",
            title="Software Construction & Development",
            session_type="Theory",
            instructor_id="INS-01",
            room_number="R-101",
            section="SE-A",
            day="Tuesday",
            time_slot="09:00-10:00",
            section_size=40,
        )
        second = ScheduleEntry(
            course_code="COAL",
            title="Computer Org. & Assembly Language",
            session_type="Theory",
            instructor_id="INS-02",
            room_number="Lab-1",
            section="SE-A",
            day="Tuesday",
            time_slot="09:00-10:00",
            section_size=40,
        )
        tt.add_entry(first)
        ok, errors = self.scheduler.validate_entry(second, tt)
        self.assertFalse(ok)
        self.assertTrue(any("Section conflict" in e for e in errors))

    def test_invalid_manual_edit_rejected_and_rolled_back(self) -> None:
        """5. An invalid manual edit is rejected and does not modify the entry."""
        tt = self.scheduler.generate_timetable()
        target = tt.entries[0]
        original_day = target.day
        original_slot = target.time_slot
        # Move target onto another existing entry's day/time/room
        other = tt.entries[1]
        ok, errors = self.scheduler.apply_edit(
            tt,
            target.entry_id,
            day=other.day,
            time_slot=other.time_slot,
            room_number=other.room_number,
        )
        self.assertFalse(ok)
        self.assertTrue(len(errors) > 0)
        self.assertEqual(target.day, original_day)
        self.assertEqual(target.time_slot, original_slot)

    def test_room_capacity_and_type_rejected(self) -> None:
        """6. Insufficient room capacity and wrong room type for a lab are rejected."""
        tt = Timetable(days=self.scheduler.days, time_slots=self.scheduler.time_slots)
        # SE-A size is 40, R-102 holds 35 and is a Lecture room
        bad_lab = ScheduleEntry(
            course_code="SCD",
            title="Software Construction & Development",
            session_type="Lab",
            instructor_id="INS-01",
            room_number="R-102",
            section="SE-A",
            day="Monday",
            time_slot="09:00-10:00",
            section_size=40,
        )
        ok, errors = self.scheduler.validate_entry(bad_lab, tt)
        self.assertFalse(ok)
        self.assertTrue(any("Capacity conflict" in e for e in errors))
        self.assertTrue(any("Room type conflict" in e for e in errors))

    def test_instructor_availability_rejected(self) -> None:
        """7. Scheduling when an instructor is unavailable is rejected."""
        tt = Timetable(days=self.scheduler.days, time_slots=self.scheduler.time_slots)
        # INS-01 is unavailable on Wednesday 12:00-13:00 in sample_data.json
        entry = ScheduleEntry(
            course_code="DB",
            title="Database Systems",
            session_type="Theory",
            instructor_id="INS-01",
            room_number="R-101",
            section="SE-B",
            day="Wednesday",
            time_slot="12:00-13:00",
            section_size=35,
        )
        ok, errors = self.scheduler.validate_entry(entry, tt)
        self.assertFalse(ok)
        self.assertTrue(any("Availability conflict" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
