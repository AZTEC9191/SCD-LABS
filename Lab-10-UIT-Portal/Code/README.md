# SCD Lab 10 - Student Portal replica
Fahad Salman, 24SP-017-SE, CSE-301

## 1. Gen-AI tool
Claude (Claude Sonnet 5.6, by Anthropic)

## 2. Screenshots
See the `screenshots/` folder.

## 3. Codebase
HTML, CSS and JavaScript (ES modules), no framework or build step.

| File | Job |
|---|---|
| js/data.js | demo data |
| js/attendance.js | pure attendance rules (tested) |
| js/attendance-views.js | warnings, register, correction request |
| js/views.js | pages and menu table |
| js/app.js | login, routing, events |
| js/ui.js, js/store.js | HTML helpers, storage |

Refactoring applied: separate modules (one job each), extracted helper functions, named constants instead of magic numbers, data separated from UI, a single menu table instead of repeated sidebar/route code.

## 4. Added feature: Attendance Guard
- Warns when a course is below 75%, or when 3 or fewer absences remain before it drops below.
- Says how many classes in a row are needed to recover, or if recovery is no longer possible.
- Possible marking error: the student ticks "I was present" on a class marked absent. The portal shows the corrected percentage and writes a correction request to the teacher. It cannot detect teacher mistakes by itself; it compares the official mark with the student's own record.

## Run
`npm start`, then open http://localhost:8000 . Tests: `npm test`. Demo login is prefilled.

## Deploy on Render
1. Push this folder to a GitHub repository.
2. Render: New > Static Site > pick the repository.
3. Build command: leave empty. Publish directory: `.`
4. Create, then open the onrender.com link.

Demo only: login is not real security, and data other than the course and attendance figures is sample data.
