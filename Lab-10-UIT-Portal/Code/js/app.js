import { STUDENT, DEMO_PASSWORD } from "./data.js";
import { MENU, todos } from "./views.js";
import { coursePage, toggleClaim } from "./attendance-views.js";
import { load, save } from "./store.js";

const app = document.querySelector("#app");
const routes = new Map(MENU.flatMap((m) => m.items ?? [m]).map((m) => [m.id, m]));
let loggedIn = load("loggedIn", false);

const currentRoute = () => location.hash.slice(2).split("/");

function loginScreen() {
  return `<div class="login"><form id="login-form">
    <div class="mark">SP</div>
    <div><h1>Student Portal</h1><div class="muted">Unofficial SCD lab demo. Not the real UIT portal.</div></div>
    <label>Registration No<input type="text" name="regNo" value="${STUDENT.regNo}" readonly></label>
    <label>Password (demo account)<input type="password" name="password" value="${DEMO_PASSWORD}" readonly></label>
    <button>Sign in</button></form></div>`;
}

function sidebar(active) {
  const item = (m) => `<a href="#/${m.id}" class="${m.id === active ? "active" : ""}">${m.icon ?? ""} ${m.label}</a>`;
  const group = (g) => `<details ${g.items.some((i) => i.id === active) ? "open" : ""}><summary>${g.icon} ${g.label}</summary>${g.items.map(item).join("")}</details>`;
  return `<aside><div class="brand">UITU Student Portal<div class="muted">Demo clone</div></div>${MENU.map((m) => (m.items ? group(m) : item(m))).join("")}</aside>`;
}

function render() {
  if (!loggedIn) { app.innerHTML = loginScreen(); return; }
  const [id = "dashboard", param] = currentRoute();
  const route = routes.get(id) ?? routes.get("dashboard");
  const content = route.id === "attendance" && param ? coursePage(param) : route.view();
  app.innerHTML = `<div class="layout">${sidebar(route.id)}<main>
    <header><div><h1>${route.label}</h1><div class="muted">${STUDENT.name} · ${STUDENT.regNo} · ${new Date().toDateString()}</div></div>
    <button class="btn-light" data-logout>Log out</button></header>${content}</main></div>`;
}

function setLoggedIn(value) {
  loggedIn = value;
  save("loggedIn", value);
  location.hash = "#/dashboard";
  render();
}

app.addEventListener("submit", (event) => {
  event.preventDefault();
  if (event.target.id === "login-form") return setLoggedIn(true);
  const task = new FormData(event.target).get("task").trim();
  if (task) save("todos", [...todos(), [task, false]]);
  render();
});

app.addEventListener("change", ({ target }) => {
  const { todo, claim, code } = target.dataset;
  if (todo !== undefined) save("todos", todos().map(([t, d], i) => [t, i === Number(todo) ? target.checked : d]));
  else if (claim) toggleClaim(code, Number(claim), target.checked);
  else return;
  const scroll = window.scrollY;
  render();
  window.scrollTo(0, scroll);
});

app.addEventListener("click", ({ target }) => {
  if (target.matches("[data-logout]")) setLoggedIn(false);
  if (target.matches("[data-print]")) window.print();
  if (target.matches("[data-copy]")) {
    navigator.clipboard.writeText(document.querySelector("#draft").value).then(() => (target.textContent = "Copied"));
  }
});

window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
render();
