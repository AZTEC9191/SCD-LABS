"""Timetable and ScheduleEntry models with JSON save/load and CSV export."""

import csv
import json
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Any, Optional


@dataclass
class ScheduleEntry:
    """A single scheduled class session in the weekly timetable."""

    course_code: str
    title: str
    session_type: str  # "Theory" or "Lab"
    instructor_id: str
    room_number: str
    section: str
    day: str
    time_slot: str
    section_size: int = 30
    entry_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    @property
    def is_lab(self) -> bool:
        return self.session_type.lower() == "lab"

    @property
    def label(self) -> str:
        suffix = " (Lab)" if self.is_lab else ""
        return f"{self.course_code}{suffix}"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScheduleEntry":
        return cls(
            course_code=str(data["course_code"]),
            title=str(data.get("title", data["course_code"])),
            session_type=str(data.get("session_type", "Theory")),
            instructor_id=str(data["instructor_id"]),
            room_number=str(data["room_number"]),
            section=str(data["section"]),
            day=str(data["day"]),
            time_slot=str(data["time_slot"]),
            section_size=int(data.get("section_size", 30)),
            entry_id=str(data.get("entry_id", uuid.uuid4().hex[:8])),
        )


class Timetable:
    """Stores scheduled entries along with configured days and time slots."""

    def __init__(
        self,
        days: Optional[List[str]] = None,
        time_slots: Optional[List[str]] = None,
        entries: Optional[List[ScheduleEntry]] = None,
    ) -> None:
        self.days: List[str] = list(days or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        self.time_slots: List[str] = list(
            time_slots or ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-13:00"]
        )
        self.entries: List[ScheduleEntry] = list(entries or [])

    def add_entry(self, entry: ScheduleEntry) -> None:
        self.entries.append(entry)

    def remove_entry(self, entry_id: str) -> Optional[ScheduleEntry]:
        for idx, entry in enumerate(self.entries):
            if entry.entry_id == entry_id:
                return self.entries.pop(idx)
        return None

    def get_entry(self, entry_id: str) -> Optional[ScheduleEntry]:
        for entry in self.entries:
            if entry.entry_id == entry_id:
                return entry
        return None

    def get_entries_at(self, day: str, time_slot: str) -> List[ScheduleEntry]:
        return [e for e in self.entries if e.day == day and e.time_slot == time_slot]

    def clone(self) -> "Timetable":
        return Timetable(
            days=list(self.days),
            time_slots=list(self.time_slots),
            entries=[ScheduleEntry.from_dict(e.to_dict()) for e in self.entries],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "days": self.days,
            "time_slots": self.time_slots,
            "entries": [e.to_dict() for e in self.entries],
        }

    def save_json(self, filepath: str | Path, extra_data: Optional[Dict[str, Any]] = None) -> None:
        payload: Dict[str, Any] = {}
        if extra_data:
            payload.update(extra_data)
        payload.update(self.to_dict())
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, filepath: str | Path) -> "Timetable":
        data = json.loads(Path(filepath).read_text(encoding="utf-8"))
        entries = [ScheduleEntry.from_dict(e) for e in data.get("entries", [])]
        return cls(
            days=data.get("days"),
            time_slots=data.get("time_slots"),
            entries=entries,
        )

    def export_csv(self, filepath: str | Path, instructor_names: Optional[Dict[str, str]] = None) -> None:
        """Export a readable weekly grid CSV."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        names = instructor_names or {}

        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Time Slot"] + self.days)
            for slot in self.time_slots:
                row = [slot]
                for day in self.days:
                    matches = self.get_entries_at(day, slot)
                    if not matches:
                        row.append("Free")
                    else:
                        cell_parts = []
                        for e in matches:
                            inst_name = names.get(e.instructor_id, e.instructor_id)
                            cell_parts.append(
                                f"{e.label} - {e.room_number} | {e.section} | {inst_name}"
                            )
                        row.append("  //  ".join(cell_parts))
                writer.writerow(row)
