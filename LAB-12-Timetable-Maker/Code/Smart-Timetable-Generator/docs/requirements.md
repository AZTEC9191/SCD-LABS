# Requirements Analysis — Smart University Timetable Generator

## 1. Actors
- **Administrator / Student User:** Manages courses, instructors, classrooms, and scheduling slots; generates, views, edits, validates, saves, and exports timetables; submits natural-language requests to the AI assistant.
- **Online AI Service (Gemini / OpenAI API):** Interprets natural-language scheduling requests and returns structured edit proposals (never directly mutates the timetable).

## 2. Functional Requirements
- **FR-01 Manage Courses:** Add, view, update, and remove courses with course code, title, credit hours, theory/lab sessions, assigned instructor, section, and section size. (`SCD` is 4 credit hours: 3 theory + 1 lab.)
- **FR-02 Manage Instructors:** Register instructors with ID, name, assigned courses, and available days/time slots.
- **FR-03 Manage Classrooms:** Register rooms with room number, capacity, and room type (`Lecture` or `Lab`).
- **FR-04 Define Scheduling Slots:** Configurable working days (default Mon–Fri) and time slots (default 4 one-hour slots per day).
- **FR-05 Generate Timetable:** Dynamically generate conflict-free weekly timetables using greedy + randomized backtracking search so multiple valid variations can be produced.
- **FR-06 View Timetable:** Display a clean, readable weekly grid showing course, session type, instructor, room, section, day, and time.
- **FR-07 Edit Timetable:** Allow manual edits to day, time slot, classroom, or instructor; validate every proposed change before applying.
- **FR-08 Validate Timetable:** Detect and report all scheduling conflicts. Invalid edits are rejected and cannot corrupt or overwrite an approved schedule.
- **FR-09 Save and Export:** Save/load full project state in JSON format and export the timetable grid to CSV.
- **AI Enhancement:** Accept natural-language requests (e.g., `"Move SCD Lab to Tuesday 10:00-11:00"`), parse via an online AI API into a structured proposal, validate it through the scheduler engine, and ask the user to confirm before applying.

## 3. Non-Functional Requirements
- **Modularity & Testability:** Core domain models, scheduler, and validator are completely decoupled from the GUI so `unittest` can verify them independently.
- **Usability:** Modern desktop interface built with `customtkinter` with clear error messages for conflict rejections.
- **Reliability & Data Integrity:** Failed edits roll back automatically; AI outputs are always validated before application.
- **Performance:** Generation and conflict detection finish in well under 1 second for typical department datasets.
- **Portability:** Pure Python desktop app using standard libraries plus `customtkinter`.

## 4. Scheduling Constraints
1. **Instructor constraint:** An instructor cannot teach two classes in overlapping time slots.
2. **Room constraint:** A classroom cannot host two classes in overlapping time slots.
3. **Section constraint:** A student section cannot attend two classes in overlapping time slots.
4. **Instructor availability:** Classes must be scheduled only when the assigned instructor is available.
5. **Room capacity:** Room capacity must be greater than or equal to expected section size.
6. **Room type:** A lab session must be assigned to a `Lab` room (and theory sessions prefer `Lecture` rooms).

## 5. Assumptions
- Each time slot represents a discrete 1-hour interval.
- A 4-credit-hour course consists of 3 theory sessions and 1 lab session per week; a 3-credit-hour course consists of 3 theory sessions per week.
- An internet connection and API key (`GEMINI_API_KEY` or `OPENAI_API_KEY`) are required for the live online AI feature.
