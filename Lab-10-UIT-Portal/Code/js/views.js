import { STUDENT, COURSES, FEE_ITEMS, LEDGER, DEGREE, ANNOUNCEMENTS, DEFAULT_TODOS, ACTIVITY } from "./data.js";
import { alerts, attendancePage } from "./attendance-views.js";
import { load } from "./store.js";
import { card, grid, table, page, pill, list, pkr, esc } from "./ui.js";

const average = (COURSES.reduce((sum, c) => sum + (c.attended / c.conducted) * 100, 0) / COURSES.length).toFixed(1);
const total = FEE_ITEMS.reduce((sum, [, amount]) => sum + amount, 0);
export const todos = () => load("todos", DEFAULT_TODOS);

const todoCard = (size) => card("To-do list",
  list(todos().map(([text, done], i) => `<label class="${done ? "done" : ""}"><input type="checkbox" data-todo="${i}" ${done ? "checked" : ""}> ${esc(text)}</label>`))
  + `<form class="row" id="todo-form"><input type="text" name="task" placeholder="Add a task" required maxlength="80"><button>Add</button></form>`, size);

const coursesTable = () => table(["Course", "Teacher", "Timings", "Room"],
  COURSES.map((c) => [`<a href="#/attendance/${c.code}">${c.name}</a><br><span class="muted">${c.code}</span>`, c.teacher, c.time, c.room]));

const courseCards = () => `<div class="courses">${COURSES.map((c, i) =>
  `<a class="course tone${i % 4}" href="#/attendance/${c.code}"><b>${c.name}</b><span>👤 ${c.teacher}</span><span>🕒 ${c.time}</span><span>📍 ${c.room}</span>
   <span class="bar"><i style="width:${Math.round((c.attended / c.conducted) * 100)}%"></i></span><small>${c.code} · ${Math.round((c.attended / c.conducted) * 100)}% attendance</small></a>`).join("")}</div>`;

const banner = () => `<section class="banner"><div><h2>👋 Welcome back, ${STUDENT.name.split(" ")[0]}!</h2>
  <p>Semester ${STUDENT.semester} of 8 · ${STUDENT.session}. Check your attendance before it slips.</p>
  <a class="btn" href="#/attendance">View attendance →</a></div><span aria-hidden="true">🎓</span></section>`;

function calendar() {
  const now = new Date();
  const [year, month] = [now.getFullYear(), now.getMonth()];
  const blanks = (new Date(year, month, 1).getDay() + 6) % 7;
  const days = Array.from({ length: new Date(year, month + 1, 0).getDate() }, (_, i) => `<span class="${i + 1 === now.getDate() ? "today" : ""}">${i + 1}</span>`);
  return `<div class="calendar">${["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"].map((d) => `<b>${d}</b>`).join("")}${"<span></span>".repeat(blanks)}${days.join("")}</div>`;
}

const ledgerRows = () => {
  let balance = 0;
  return LEDGER.map(([date, text, amount]) => [date, text, pkr(amount), pkr((balance += amount))]);
};

function dashboard() {
  const stat = (label, value, icon, tone) => `<section class="card stat s3 tone${tone}"><i>${icon}</i><span class="muted">${label}</span><b>${value}</b></section>`;
  const degree = Math.round((DEGREE.earned / DEGREE.required) * 100);
  const link = (href) => `<p><a href="#/${href}">View all</a></p>`;
  return banner()
    + grid(stat("Current balance", "PKR 0", "💳", 1), stat("CGPA", STUDENT.cgpa, "⭐", 0), stat("Registered courses", COURSES.length, "📚", 2), stat("Average attendance", `${average}%`, "✅", 3))
    + alerts()
    + grid(card("My courses", courseCards()))
    + grid(card(new Date().toLocaleString("en", { month: "long", year: "numeric" }), calendar(), "s4"), card("Announcements", list(ANNOUNCEMENTS.map(([d, t]) => `<b>${d}</b> ${t}`)), "s8"))
    + grid(
      card("My overview", list([STUDENT.name, STUDENT.regNo, STUDENT.program, `Semester ${STUDENT.semester}, Section ${STUDENT.section}`, `${STUDENT.session} - Active`]), "s4"),
      card("My activity", list(ACTIVITY), "s4"),
      card("Degree completion", `<div class="ring" style="--p:${degree}"><span>${degree}%</span></div><p class="muted">${DEGREE.earned} of ${DEGREE.required} credit hours (sample)</p>`, "s4"))
    + grid(
      todoCard("s6"),
      card("My GPA (sample trend)", table(["Sem 1", "Sem 2", "Sem 3", "Sem 4", "Sem 5"], [[2.4, 2.55, 2.61, 2.58, STUDENT.cgpa]]), "s6"),
      card("Feedbacks / surveys", list(["Fall 2026 course feedback " + pill("warning", "Open")]), "s6"),
      card("Financial ledger", table(["Date", "Description", "Amount", "Balance"], ledgerRows().slice(-4)) + link("ledger")));
}

const perCourse = (title, heads, build, note) => () => page(title, ["Course", ...heads], COURSES.map((c, i) => [`${c.code} ${c.name}`, ...build(c, i)]), note);
const admit = (title, filter) => () => page(`${title} - ${STUDENT.name} (${STUDENT.regNo})`, ["Code", "Course", "Teacher"],
  COURSES.filter(filter).map((c) => [c.code, c.name, c.teacher]), `Demo only, not a valid admit card.</p><button data-print>Print</button><p>`);
const note = (title, text) => () => grid(card(title, `<p>${text}</p>`));

// The sidebar and the router are both generated from this one table.
export const MENU = [
  { id: "dashboard", label: "Dashboard", icon: "🏠", view: dashboard },
  { id: "courses", label: "Course", icon: "📖", view: () => grid(card(`My courses - Semester ${STUDENT.semester}`, coursesTable())) },
  { label: "Exam", icon: "📝", items: [
    { id: "results", label: "Assessment Result", view: perCourse("Assessment result", ["Quizzes /10", "Assignments /10", "Mid /30"], (_, i) => [7 + (i % 3), 8 + (i % 2), 19 + ((i * 3) % 9)]) },
    { id: "seating", label: "Exam Seating Plan", view: perCourse("Exam seating plan", ["Date", "Room", "Seat"], (_, i) => [`${11 + i} Jan 2027`, `R-30${1 + (i % 3)}`, `A-${17 + i}`]) },
    { id: "online", label: "Online Exam", view: note("Online exam", "No online exam is scheduled right now.") },
    { id: "transcript", label: "Unofficial Transcript", view: perCourse("Unofficial transcript", ["Status"], () => ["In progress"], `CGPA ${STUDENT.cgpa}`) },
    { id: "admit", label: "Print Admit Card", view: admit("Admit card", (c) => !c.code.endsWith("P")) },
    { id: "lab-admit", label: "Print Lab Admit Card", view: admit("Lab admit card", (c) => c.code.endsWith("P")) },
  ] },
  { label: "Fee", icon: "💰", items: [
    { id: "fee", label: "Current Semester Fee", view: () => page(`${STUDENT.session} fee`, ["Item", "Amount"],
      [...FEE_ITEMS.map(([n, a]) => [n, pkr(a)]), ["<b>Total</b>", `<b>${pkr(total)}</b>`], ["Status", pill("safe", "Paid")]], "Sample amounts, not official.") },
    { id: "ledger", label: "Financial Ledger", view: () => page("Financial ledger", ["Date", "Description", "Amount", "Balance"], ledgerRows()) },
  ] },
  { label: "General", icon: "🗂️", items: [
    { id: "timetable", label: "Time Table", view: perCourse("Time table", ["Timings", "Room"], (c) => [c.time, c.room], "") },
    { id: "todo", label: "Todo List", view: () => grid(todoCard()) },
    { id: "attendance", label: "Attendance", view: attendancePage },
    { id: "communication", label: "New Communication", view: note("New communication", `To report attendance, open <a href="#/attendance">Attendance</a>, choose a course and copy the correction request.`) },
    { id: "roadmap", label: "Road Map", view: () => page("Road map", ["Semester", "Status"], [1, 2, 3, 4, 5, 6, 7, 8].map((n) => [`Semester ${n}`, n < 6 ? "Completed" : n === 6 ? "In progress" : "Upcoming"])) },
    { id: "workflow", label: "Work Flow", view: note("Work flow", "No pending requests.") },
    { id: "password", label: "Change Password", view: note("Change password", "Disabled in this demo. Never type a real password into a demo site.") },
    { id: "plo", label: "PLO Attainment", view: () => page("Program outcome attainment", ["Outcome", "Attainment"], [["Engineering knowledge", "72%"], ["Problem analysis", "68%"], ["Design of solutions", "75%"], ["Communication", "81%"]]) },
  ] },
  { label: "Registration", icon: "🧾", items: [{ id: "registration", label: "Coming later", view: note("Registration", "This section is not part of this version.") }] },
];
