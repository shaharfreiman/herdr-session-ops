const PLACEHOLDER = /\{(pr|pr_repo|id)\}/g;
const FROM_STATE = { pr: /^\d+$/, id: /^\w[\w.-]*$/ };

export function fill(text, vars) {
  return String(text).replace(PLACEHOLDER, (_m, k) => vars[k] ?? "");
}

export function unsafeVars(templates, vars) {
  const used = new Set(templates.flatMap((x) => [...String(x).matchAll(PLACEHOLDER)].map((m) => m[1])));
  for (const k of ["pr", "id"]) {
    if (used.has(k) && !FROM_STATE[k].test(vars[k] ?? "")) return `{${k}} is ${JSON.stringify(vars[k] ?? "")}, not a plain value`;
  }
  return null;
}
