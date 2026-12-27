import { COURSES, SAMPLE_CLAIMS } from "./data.js";
import { analyse, buildSessions, percentage, MINIMUM } from "./attendance.js";
import { load, save } from "./store.js";
import { card, grid, table, pill } from "./ui.js";

const claimsFor = (code) => load("claims", SAMPLE_CLAIMS)[code] ?? [];

function review(course) {
  const sessions = buildSessions(course, SAMPLE_CLAIMS[course.code]);
  const claims = claimsFor(course.code);
  const disputed = sessions.filter((s) => !s.present && claims.includes(s.number)).map((s) => s.number);
  return { sessions, disputed, corrected: percentage(course.attended + disputed.length, course.conducted), ...analyse(course) };
}

export function alerts() {
  return COURSES.map((c) => {
    const r = review(c);
    const link = `<a href="#/attendance/${c.code}">${c.code}</a>`;
    let html = r.level === "safe" ? "" : `<div class="alert ${r.level}">${link} ${c.name}: ${r.message}</div>`;
    if (r.disputed.length) {
      const effect = c.attended / c.conducted < MINIMUM && r.corrected >= MINIMUM * 100 ? " This would put you back above 75%." : "";
      html += `<div class="alert warning">${link}: possible marking error. Your record says you attended ${r.disputed.length} class(es) marked absent (${percentage(c.attended, c.conducted)}% → ${r.corrected}% if corrected).${effect}</div>`;
    }
    return html;
  }).join("");
}

export function attendancePage() {
  const rows = COURSES.map((c) => {
    const r = review(c);
    return [`<a href="#/attendance/${c.code}">${c.code}</a><br>${c.name}`, c.teacher, c.scheduled, c.conducted, c.attended,
      pill(r.level, `${percentage(c.attended, c.conducted)}%`)];
  });
  return alerts() + grid(card("Attendance", table(["Course", "Faculty", "Scheduled", "Conducted", "Attended", "Percentage"], rows)
    + `<p class="muted">Open a course to check each class and report a marking mistake.</p>`));
}

export function coursePage(code) {
  const course = COURSES.find((c) => c.code === code);
  if (!course) return attendancePage();
  const r = review(course);
  const claims = claimsFor(code);
  const rows = r.sessions.map((s) => [`Class ${s.number}`, pill(s.present ? "safe" : "danger", s.present ? "Present" : "Absent"),
    s.present ? "" : `<label><input type="checkbox" data-claim="${s.number}" data-code="${code}" ${claims.includes(s.number) ? "checked" : ""}> I was present</label>`]);
  const email = `Respected ${course.teacher},\n\nI believe my attendance in ${course.name} (${code}) was marked incorrectly. I was present in class number(s) ${r.disputed.join(", ")} but the portal shows absent. Could you please check the register?\n\nThank you.\nFahad Salman Siddiqui (24SP-017-SE)`;
  const draft = r.disputed.length
    ? card("Correction request", `<textarea id="draft">${email}</textarea><div class="row"><button data-copy>Copy message</button></div>`)
    : "";
  return grid(card(`${code} - ${course.name}`, `<div class="alert ${r.level}">${r.message}</div>` + table(["Session", "Portal says", "My record"], rows)), draft);
}

export function toggleClaim(code, number, checked) {
  const all = load("claims", SAMPLE_CLAIMS);
  const set = new Set(all[code] ?? []);
  checked ? set.add(number) : set.delete(number);
  save("claims", { ...all, [code]: [...set] });
}
