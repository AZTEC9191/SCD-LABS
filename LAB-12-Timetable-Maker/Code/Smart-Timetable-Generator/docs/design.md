# System Design — Smart University Timetable Generator

## 1. Architecture Overview
The application follows a clean separation of concerns:
- **Domain Models (`src/course.py`, `src/instructor.py`, `src/classroom.py`, `src/timetable.py`):** Represent entities and handle JSON/CSV serialization.
- **Scheduling & Validation Engine (`src/scheduler.py`):** Enforces all 6 hard constraints and performs randomized backtracking to generate dynamic, conflict-free timetables.
- **AI Assistant (`src/ai_assistant.py`):** Sends natural-language requests to an online AI API (Gemini or OpenAI) and returns a structured JSON edit proposal that must pass `Scheduler.validate_entry()`.
- **Desktop GUI (`src/main.py`):** Modern dark/light desktop application built with `customtkinter`.

## 2. Data Design (JSON Schema)
All entities are persisted in `data/sample_data.json` with keys: `days`, `time_slots`, `sections`, `instructors`, `classrooms`, and `courses`. Exported timetables are saved as JSON (with `entries` array) or CSV (weekly grid).

## 3. Core Algorithms
### Constraint Validation (`validate_entry`)
Checks a candidate `ScheduleEntry` against:
1. Instructor existence & availability for `(day, time_slot)`
2. Room existence, capacity (`room.capacity >= course.section_size`), and type (`Lab` required for lab sessions)
3. Instructor double-booking
4. Room double-booking
5. Section double-booking

### Dynamic Timetable Generation (`generate_timetable`)
1. Expands each course into session tasks (`theory_sessions` + `lab_sessions`).
2. Orders more constrained sessions first (lab sessions and larger sections first) with optional randomization seed so clicking **Generate New Variant** creates alternative valid timetables.
3. Uses backtracking to assign `(day, time_slot, room)` tuples while checking `validate_entry()` at each step.

## 4. Design Diagrams
Paste the Mermaid blocks into [mermaid.live](https://mermaid.live) to export `usecase.png` and `class_diagram.png` into this folder.

### Use Case Diagram
```mermaid
flowchart LR
    User(["Administrator / Student"])
    AI(["Online AI Service"])
    subgraph System["Smart University Timetable Generator"]
        UC1(("Manage Courses"))
        UC2(("Manage Instructors"))
        UC3(("Manage Classrooms"))
        UC4(("Define Days & Slots"))
        UC5(("Generate Timetable"))
        UC6(("View Weekly Grid"))
        UC7(("Edit Class Entry"))
        UC8(("Validate Constraints"))
        UC9(("Save JSON / Export CSV"))
        UC10(("AI Edit Proposal"))
    end
    User --> UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7 & UC9 & UC10
    UC5 -.->|"includes"| UC8
    UC7 -.->|"includes"| UC8
    UC10 -.->|"includes"| UC8
    UC10 <--> AI
```

### Class Diagram
```mermaid
classDiagram
    class Course {
        +str course_code
        +str title
        +int credit_hours
        +int theory_sessions
        +int lab_sessions
        +str instructor_id
        +str section
        +int section_size
    }
    class Instructor {
        +str instructor_id
        +str name
        +list assigned_courses
        +dict available_slots
        +is_available(day, slot) bool
    }
    class Classroom {
        +str room_number
        +int capacity
        +str room_type
        +is_suitable(size, requires_lab) bool
    }
    class ScheduleEntry {
        +str course_code
        +str title
        +str session_type
        +str instructor_id
        +str room_number
        +str section
        +str day
        +str time_slot
    }
    class Timetable {
        +list entries
        +list days
        +list time_slots
        +save_json(filepath)
        +export_csv(filepath)
    }
    class Scheduler {
        +generate_timetable(randomize) Timetable
        +validate_entry(entry, timetable) tuple
        +find_conflicts(timetable) list
    }
    class AIAssistant {
        +propose_change(prompt, context) dict
    }
    Timetable "1" *-- "*" ScheduleEntry
    Scheduler --> Timetable
    Scheduler --> Course
    Scheduler --> Instructor
    Scheduler --> Classroom
    AIAssistant ..> Timetable
```
