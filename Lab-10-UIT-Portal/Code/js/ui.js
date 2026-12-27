export const esc = (text) => String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const pkr = (n) => `PKR ${n.toLocaleString("en-PK")}`;
export const card = (title, body, size = "") => `<section class="card ${size}"><h2>${title}</h2>${body}</section>`;
export const grid = (...cards) => `<div class="grid">${cards.join("")}</div>`;
export const table = (heads, rows) =>
  `<div class="scroll"><table><tr>${heads.map((h) => `<th>${h}</th>`).join("")}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</table></div>`;
export const pill = (level, text) => `<span class="pill ${level}">${text}</span>`;
export const list = (items) => `<ul class="list">${items.map((i) => `<li>${i}</li>`).join("")}</ul>`;
export const page = (title, heads, rows, note = "Sample data for demonstration.") =>
  grid(card(title, table(heads, rows) + `<p class="muted">${note}</p>`));
