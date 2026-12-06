export const TURN_TIMEOUT_MS = 180000;
const MAX_MESSAGES = 200;
const MAX_CHATS = 300;
export const SUMMARY_REQUEST = "\nGive the short summary now; there is no question yet.";

export function newChat() {
  return { sessionId: null, messages: [], busy: false };
}

export function restore(saved) {
  const chat = newChat();
  if (!saved || typeof saved !== "object") return chat;
  if (typeof saved.sessionId === "string" && saved.sessionId) chat.sessionId = saved.sessionId;
  chat.busy = saved.busy === true && Date.now() - Number(saved.at) < TURN_TIMEOUT_MS;
  if (Array.isArray(saved.messages)) {
    chat.messages = saved.messages.filter((m) => m && typeof m.text === "string" && ["you", "claude", "error"].includes(m.who))
      .map((m) => ({ who: m.who, text: m.text }));
  }
  return chat;
}

export function remember(all, key, chat) {
  const next = { ...(all && typeof all === "object" ? all : {}) };
  delete next[key];
  next[key] = { sessionId: chat.sessionId, messages: chat.messages.slice(-MAX_MESSAGES), busy: chat.busy, at: Date.now() };
  const keys = Object.keys(next);
  for (const old of keys.slice(0, Math.max(0, keys.length - MAX_CHATS))) delete next[old];
  return next;
}

export function turnArgs(spec, sessionId, question) {
  const prompt = sessionId ? question : `${spec.firstPrompt ?? ""}${question}`;
  return [
    ...(spec.baseArgv ?? []).slice(1),
    ...(sessionId ? ["--resume", String(sessionId)] : []),
    "--", `${prompt}\n`,
  ];
}

function parse(r) {
  try {
    const out = JSON.parse(r.stdout);
    return out && typeof out === "object" ? out : null;
  } catch {
    return null;
  }
}

const tail = (text) => String(text ?? "").trim().split("\n").filter(Boolean).pop()?.slice(-200) ?? "";

async function converse(chat, { spec, question, exec, changed, shown }) {
  const args = turnArgs(spec, chat.sessionId, question);
  if (shown) chat.messages.push({ who: "you", text: shown });
  chat.busy = true;
  await changed();
  try {
    const r = await exec("claude", args, { cwd: spec.cwd, timeout: TURN_TIMEOUT_MS });
    const out = parse(r);
    if (out?.session_id) chat.sessionId = String(out.session_id);
    if (r.code === 0 && out && !out.is_error && typeof out.result === "string") chat.messages.push({ who: "claude", text: out.result });
    else chat.messages.push({ who: "error", text: `claude failed (exit ${r.code})${out?.result ? `: ${tail(out.result)}` : tail(r.stderr) ? `: ${tail(r.stderr)}` : out ? "" : ": no JSON result"}` });
  } catch (e) {
    chat.messages.push({ who: "error", text: `claude did not finish: ${e?.message ?? e}` });
  } finally {
    chat.busy = false;
  }
  await changed();
  return true;
}

export async function runTurn(chat, { spec, text, exec, changed = () => {} }) {
  const question = String(text ?? "").trim();
  if (chat.busy || !question || !spec) return false;
  return converse(chat, { spec, question, exec, changed, shown: question });
}

export async function runSummary(chat, { spec, exec, changed = () => {} }) {
  if (chat.busy || chat.messages.length || !spec) return false;
  return converse(chat, { spec, question: SUMMARY_REQUEST, exec, changed });
}

export function retrySummary(chat, ctx) {
  if (chat.busy || chat.messages.length !== 1 || chat.messages[0].who !== "error") return false;
  chat.messages = [];
  return runSummary(chat, ctx);
}

export function split(chat) {
  const first = chat.messages[0];
  const summary = first && first.who !== "you" ? first : null;
  return { summary, rest: summary ? chat.messages.slice(1) : chat.messages };
}

const SKIP = new Set(["id", "ref", "label", "kindLabel", "kind", "title", "topic"]);
const FIELDS = [
  ["stage", "stage"],
  ["status", "status"],
  ["decision", "decision"],
  ["note", "note"],
  ["where", "where"],
  ["link", "link"],
  ["commit", "commit"],
  ["working", "orchestrator is on"],
  ["handler", "handled by"],
  ["question", "waiting on you"],
  ["batch", "batch"],
];

export function aboutRows(card) {
  const c = card ?? {};
  const shown = (v) => v != null && v !== "" && typeof v !== "object";
  const known = FIELDS.filter(([k]) => shown(c[k])).map(([k, name]) => ({ key: k, name, value: String(c[k]) }));
  const named = new Set(FIELDS.map(([k]) => k));
  const rest = Object.keys(c).filter((k) => !named.has(k) && !SKIP.has(k) && shown(c[k])).map((k) => ({ key: k, name: k, value: String(c[k]) }));
  return [...known, ...rest];
}
