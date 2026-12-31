# Smart University Timetable Generator

**Course:** CSE-301 Software Construction and Development — Lab #12  
**University:** UIT University

A modern Python desktop application (`customtkinter`) that dynamically generates conflict-free weekly university timetables, enforces all scheduling constraints, allows interactive editing with live validation, exports to JSON/CSV, and includes an online AI-assisted editing feature.

## Features
- **Dynamic Timetable Generation:** Generates conflict-free schedules using backtracking with optional randomization (**New Variant**) to produce alternative timetables from the available slots.
- **4-Credit & 3-Credit Course Support:** Supports theory + lab sessions (e.g., `SCD` has 3 theory + 1 lab session; other courses have 3 theory sessions).
- **Hard-Constraint Validation:** Enforces all 6 constraints (no instructor, room, or section overlap; instructor availability; room capacity; and lab room type matching).
- **Modern Desktop GUI:** Dark/Light mode toggle, color-coded clickable course cards, section filter, live metrics bar, CRUD tabs for Courses/Instructors/Classrooms/Slots, and a Conflict Report view.
- **Save & Export:** Save/load full state as JSON and export readable weekly grids to CSV.
- **Online AI Assistant:** Accepts natural-language edit requests (via Gemini or OpenAI API) and translates them into structured JSON edit proposals. Every AI proposal is strictly validated by `Scheduler.validate_entry()` before the user can confirm and apply it.

## Project Structure
```text
Smart-Timetable-Generator/
├── README.md
├── src/
│   ├── main.py            # CustomTkinter desktop GUI
│   ├── course.py          # Course domain model
│   ├── instructor.py      # Instructor domain model & availability
│   ├── classroom.py       # Classroom domain model & suitability checks
│   ├── timetable.py       # ScheduleEntry, Timetable, JSON/CSV persistence
│   ├── scheduler.py       # Constraint validator & dynamic generator
│   └── ai_assistant.py    # Online Gemini/OpenAI API assistant
├── tests/
│   ├── test_scheduler.py  # Constraint & generation unit tests
│   └── test_timetable.py  # JSON, CSV & AI response parser unit tests
├── docs/
│   ├── requirements.md    # FRs, NFRs, constraints & assumptions
│   └── design.md          # Architecture, data design & Mermaid diagrams
└── data/
    └── sample_data.json   # Minimum dataset (5 courses, 3 instructors, 3 rooms, 2 sections)
```

## Setup & Execution
1. Install the GUI dependency:
   ```bash
   pip install customtkinter
   ```
2. Run the desktop application:
   ```bash
   python src/main.py
   ```
3. Run the unit tests:
   ```bash
   python -m unittest discover -s tests -v
   ```

## AI Feature Note
- Set `GEMINI_API_KEY` or `OPENAI_API_KEY` as an environment variable (or paste your key directly in the **AI Assistant** tab).
- The online AI API only **proposes** a structured edit (`entry_id`, `day`, `time_slot`, `room_number`, `instructor_id`, `explanation`).
- **Validation Rule:** The application never trusts an AI response directly. Every proposal is passed through `Scheduler.validate_entry()` and blocked if any constraint is violated. Valid proposals still require the user to click **Confirm & Apply Proposal**.
