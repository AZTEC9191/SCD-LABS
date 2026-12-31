"""Course domain model."""

from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class Course:
    """Represents a university course with theory and optional lab sessions."""

    course_code: str
    title: str
    credit_hours: int
    theory_sessions: int
    lab_sessions: int
    instructor_id: str
    section: str
    section_size: int = 30

    def __post_init__(self) -> None:
        if self.credit_hours <= 0:
            raise ValueError(f"Credit hours must be positive for {self.course_code}.")
        if self.theory_sessions < 0 or self.lab_sessions < 0:
            raise ValueError(f"Session counts cannot be negative for {self.course_code}.")
        if self.theory_sessions + self.lab_sessions == 0:
            raise ValueError(f"Course {self.course_code} must have at least one weekly session.")
        if self.section_size <= 0:
            raise ValueError(f"Section size must be positive for {self.course_code}.")

    @property
    def total_sessions(self) -> int:
        return self.theory_sessions + self.lab_sessions

    @property
    def has_lab(self) -> bool:
        return self.lab_sessions > 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Course":
        return cls(
            course_code=str(data["course_code"]).strip(),
            title=str(data["title"]).strip(),
            credit_hours=int(data["credit_hours"]),
            theory_sessions=int(data.get("theory_sessions", data["credit_hours"])),
            lab_sessions=int(data.get("lab_sessions", 0)),
            instructor_id=str(data["instructor_id"]).strip(),
            section=str(data["section"]).strip(),
            section_size=int(data.get("section_size", 30)),
        )
