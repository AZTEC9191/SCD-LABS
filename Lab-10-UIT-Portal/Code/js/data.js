// All demo data lives here, so the UI code never hard-codes it.
export const STUDENT = { name: "Fahad Salman Siddiqui", regNo: "24SP-017-SE", program: "BS Software Engineering (4 years)", session: "Fall 2026", semester: 6, section: "A", cgpa: 2.67 };
export const DEMO_PASSWORD = "demo123";

const course = (code, name, teacher, room, time, scheduled, conducted, attended) =>
  ({ code, name, teacher, room, time, scheduled, conducted, attended });

export const COURSES = [
  course("CSE-301", "Software Construction and Development", "Usman Waheed", "Computing Lab-Library", "Thu 15:30-17:25", 32, 22, 22),
  course("CSE-301P", "Software Construction and Development (Lab)", "Talha Ahmed", "Communication System Lab", "Mon 14:30-17:25", 16, 12, 7),
  course("CNS-302", "Information Security", "Fauzan Saeed", "R-301", "Thu 08:30-11:25", 48, 36, 35),
  course("CSC-302", "Parallel & Distributed Computing", "Shaukat Wasi", "Computing Lab-II", "Sat 08:30-11:25", 54, 42, 39),
  course("CSE-304", "Software Project Management", "Mujeeb Ur Rehman", "To be announced", "To be announced", 51, 36, 31),
  course("CSC-315", "Data Warehousing and Data Mining", "Syed Imran Jami", "Lab-IV, R-303, R-401", "Mon 11:30, Thu 13:30-15:25", 49, 38, 28),
  course("MSC-203", "Principles of Management", "Syed Hafeez-ur-Rahman", "R-202, R-301", "Sat 12:30-15:25", 48, 39, 32),
];

// Sample "I was there" notes: session numbers the student says were wrongly marked absent.
export const SAMPLE_CLAIMS = { "CSE-301P": [3, 6, 9] };

export const FEE_ITEMS = [["Tuition fee", 134670], ["Semester charges", 2000], ["Lab charges", 6500], ["Library fee", 1500], ["Examination fee", 3000]];
export const LEDGER = [
  ["23 Jan 2024", "Advance payment", -177170],
  ["15 Mar 2024", "Tuition fee", 134670],
  ["15 Mar 2024", "Semester charges", 2000],
  ["15 Mar 2024", "Security deposit", 10000],
  ["20 Mar 2024", "Other charges (sample)", 30500],
  ["05 Sep 2026", "Fall 2026 fee", 147670],
  ["12 Sep 2026", "Fall 2026 payment", -147670],
];
export const DEGREE = { earned: 90, required: 132 };
export const ANNOUNCEMENTS = [
  ["22 Dec", "Final exam seating plan will be posted one week before exams."],
  ["20 Dec", "SCD lab project demos take place in the last lab session."],
  ["18 Dec", "Library hours are extended to 8 PM during exam weeks."],
  ["15 Dec", "Course feedback surveys are now open."],
];
export const DEFAULT_TODOS = [["Submit SCD Lab 10", false], ["Revise Pthreads for PDC quiz", false], ["Prepare Information Security notes", false], ["Check attendance alerts", true]];
export const ACTIVITY = ["24 Dec 07:08 - Logged in", "24 Dec 07:07 - Logged out", "23 Dec 01:37 - Logged in", "12 Dec 12:21 - Logged in"];
