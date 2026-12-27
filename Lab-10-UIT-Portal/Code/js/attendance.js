// Pure attendance rules (no DOM), so they can be unit tested.
export const MINIMUM = 0.75;
const WARNING_MARGIN = 3; // warn when this few absences remain

export const percentage = (attended, conducted) => (conducted ? Math.round((attended / conducted) * 100) : 100);

export function analyse({ attended, conducted, scheduled }) {
  const remaining = scheduled - conducted;
  if (attended / conducted < MINIMUM) {
    const needed = Math.ceil((MINIMUM * conducted - attended) / (1 - MINIMUM));
    const best = percentage(attended + remaining, scheduled);
    const message = needed <= remaining
      ? `Below 75%. Attend the next ${needed} classes in a row to recover.`
      : `Below 75%. Even with all ${remaining} remaining classes you reach ${best}%. Talk to your teacher.`;
    return { level: "danger", message };
  }
  const canMiss = Math.floor(attended / MINIMUM - conducted);
  if (canMiss <= WARNING_MARGIN) {
    return { level: "warning", message: `About to drop below 75%: you can miss only ${canMiss} more class(es) in a row.` };
  }
  return { level: "safe", message: `Safe: you can miss ${Math.min(canMiss, remaining)} class(es).` };
}

// Spreads the absences evenly to build a demo session-by-session register.
export function buildSessions({ attended, conducted }, claimed = []) {
  const absences = conducted - attended;
  const absent = new Set(claimed.slice(0, absences));
  for (let n = 1; absent.size < absences && n <= conducted; n++) absent.add(n);
  return Array.from({ length: conducted }, (_, i) => ({ number: i + 1, present: !absent.has(i + 1) }));
}
