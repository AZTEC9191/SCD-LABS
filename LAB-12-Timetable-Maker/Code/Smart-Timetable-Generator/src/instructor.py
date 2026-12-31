"""Instructor domain model."""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Any


@dataclass
class Instructor:
    """Represents an instructor and their weekly availability."""

    instructor_id: str
    name: str
    assigned_courses: List[str] = field(default_factory=list)
    available_slots: Dict[str, List[str]] = field(default_factory=dict)

    def is_available(self, day: str, time_slot: str) -> bool:
        """Return True if the instructor is available at the given day and slot."""
        # If no availability restrictions are configured, assume always available.
        if not self.available_slots:
            return True
        return time_slot in self.available_slots.get(day, [])

    def set_available(self, day: str, time_slot: str, available: bool = True) -> None:
        slots = self.available_slots.setdefault(day, [])
        if available and time_slot not in slots:
            slots.append(time_slot)
        elif not available and time_slot in slots:
            slots.remove(time_slot)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Instructor":
        return cls(
            instructor_id=str(data["instructor_id"]).strip(),
            name=str(data["name"]).strip(),
            assigned_courses=list(data.get("assigned_courses", [])),
            available_slots={
                str(day): [str(s) for s in slots]
                for day, slots in data.get("available_slots", {}).items()
            },
        )
