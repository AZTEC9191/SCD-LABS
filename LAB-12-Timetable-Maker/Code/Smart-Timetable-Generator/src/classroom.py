"""Classroom domain model."""

from dataclasses import dataclass, asdict
from typing import Dict, Any


VALID_ROOM_TYPES = ("Lecture", "Lab")


@dataclass
class Classroom:
    """Represents a physical lecture room or laboratory."""

    room_number: str
    capacity: int
    room_type: str = "Lecture"

    def __post_init__(self) -> None:
        if self.capacity <= 0:
            raise ValueError(f"Room capacity must be positive for {self.room_number}.")
        normalized = self.room_type.strip().capitalize()
        if normalized not in VALID_ROOM_TYPES:
            raise ValueError(
                f"Invalid room type '{self.room_type}' for {self.room_number}. "
                f"Expected one of {VALID_ROOM_TYPES}."
            )
        self.room_type = normalized

    def is_suitable(self, section_size: int, requires_lab: bool) -> bool:
        """Check capacity and room-type suitability."""
        if self.capacity < section_size:
            return False
        if requires_lab and self.room_type != "Lab":
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Classroom":
        return cls(
            room_number=str(data["room_number"]).strip(),
            capacity=int(data["capacity"]),
            room_type=str(data.get("room_type", "Lecture")).strip(),
        )
