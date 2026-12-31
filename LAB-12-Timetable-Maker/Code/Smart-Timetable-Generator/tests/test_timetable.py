"""Unit tests for Timetable persistence, CSV export, and AI response parsing."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ai_assistant import AIAssistant, AIAssistantError
from src.scheduler import Scheduler
from src.timetable import Timetable


SAMPLE_DATA = PROJECT_ROOT / "data" / "sample_data.json"


class TestTimetableAndAI(unittest.TestCase):
    def setUp(self) -> None:
        self.scheduler = Scheduler.from_json(SAMPLE_DATA)
        self.timetable = self.scheduler.generate_timetable()

    def test_save_and_load_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved.json"
            self.timetable.save_json(path, extra_data=self.scheduler.to_data_dict())
            loaded = Timetable.load_json(path)
            self.assertEqual(len(loaded.entries), len(self.timetable.entries))
            self.assertEqual(loaded.days, self.timetable.days)
            self.assertEqual(loaded.time_slots, self.timetable.time_slots)

    def test_export_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "schedule.csv"
            names = {i.instructor_id: i.name for i in self.scheduler.instructors.values()}
            self.timetable.export_csv(path, instructor_names=names)
            self.assertTrue(path.exists())
            with path.open("r", encoding="utf-8") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0][0], "Time Slot")
            self.assertEqual(len(rows), 1 + len(self.timetable.time_slots))

    def test_ai_parse_response_valid_and_fenced(self) -> None:
        raw = (
            "```json\n"
            '{"entry_id": "abc123", "day": "Tuesday", "time_slot": "10:00-11:00", '
            '"room_number": "Lab-1", "instructor_id": "INS-01", "explanation": "Moved lab."}\n'
            "```"
        )
        parsed = AIAssistant.parse_response(raw)
        self.assertEqual(parsed["entry_id"], "abc123")
        self.assertEqual(parsed["room_number"], "Lab-1")

    def test_ai_parse_response_missing_fields_raises(self) -> None:
        with self.assertRaises(AIAssistantError):
            AIAssistant.parse_response('{"day": "Tuesday"}')


if __name__ == "__main__":
    unittest.main()
