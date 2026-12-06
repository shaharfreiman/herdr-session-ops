import argparse
import copy
import glob
import json
import os
import re
import subprocess
import sys
import time

STAGES = ("new", "waiting_on_user", "in_progress", "delegated", "done_local", "ready", "shipping", "shipped", "accepted", "rejected", "closed")
FIXER_ACTIVE_SEC = 900
FIXER_FINISHED_SEC = 2700
WORKTREE_ACTIVE_SEC = 300
TAIL_BYTES = 600_000
PR_CACHE_SEC = 60
PR_FINAL = ("MERGED", "CLOSED")
PR_CACHE_FILE = ".pr-cache.json"
NON_IMPLEMENTING = r"(?:investigat(?:e|es|ing)|verify|check|look|review|triage|research|explain|find|diagnos(?:e|ing)|measure|compare)\b"
COMMAND_MARKUP = ("<command-name>", "<local-command-stdout>", "<command-message>", "<command-args>")


def sh(*args, cwd=None):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def safe(warnings, section, fn, *args, fallback=None):
    try:
        return fn(*args)
    except Exception as e:
        warnings.append(f"{section} failed: {type(e).__name__}")
        return fallback


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def projects_root():
    return os.environ.get("SESSION_OPS_PROJECTS") or os.path.expanduser("~/.claude/projects")


def find_transcript(session_id):
    if not session_id or os.sep in session_id:
        return None
    matches = glob.glob(os.path.join(glob.escape(projects_root()), "*", f"{glob.escape(session_id)}.jsonl"))
    return max(matches, key=lambda p: mtime(p) or 0) if matches else None


def tail_lines(path, size):
    try:
        with open(path, "rb") as f:
            start = max(0, os.path.getsize(path) - size)
            f.seek(start)
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    return lines[1:] if start else lines


def records(path, size):
    for line in tail_lines(path, size):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            yield d


def block_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def is_human(d):
    if d.get("isMeta") or d.get("isSidechain"):
        return False
    t = d.get("type")
    if t == "user":
        kind = (d.get("origin") or {}).get("kind")
        if kind not in (None, "human"):
            return False
        text = block_text((d.get("message") or {}).get("content")).strip()
        return bool(text) and not text.startswith(COMMAND_MARKUP)
    if t in ("attachment", "queued_command"):
        att = d.get("attachment") or {}
        kind = (att.get("origin") or d.get("origin") or {}).get("kind")
        return kind == "human"
    return False


def human_text(d):
    if d.get("type") == "user":
        return block_text((d.get("message") or {}).get("content")).strip()
    att = d.get("attachment") or {}
    text = att.get("prompt") or att.get("text") or ""
    return text.strip() if isinstance(text, str) else ""


def transcript_state(path):
    last_text, last_human, turn_end = None, None, None
    for d in records(path, TAIL_BYTES):
        ts = d.get("timestamp")
        if d.get("type") == "assistant":
            content = (d.get("message") or {}).get("content")
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "text" and b.get("text", "").strip():
                    last_text = (ts, b["text"].strip())
        elif is_human(d):
            last_human = ts
        elif d.get("type") == "system" and d.get("subtype") == "turn_duration":
            turn_end = ts
    question = ""
    if last_text:
        tail = [l.strip() for l in last_text[1].splitlines() if l.strip()][-12:]
        question = next((l for l in reversed(tail) if l.endswith("?")), "")
    asking = bool(question and turn_end and turn_end >= last_text[0] and (not last_human or last_human < last_text[0]))
    return {
        "asking": asking,
        "asked_at": last_text[0] if last_text else None,
        "snippet": re.sub(r"[*`_#>]", "", question)[:200],
    }


def recent_messages(path, count=4):
    out = []
    for d in records(path, TAIL_BYTES):
        if d.get("type") == "assistant":
            who = "claude"
        elif is_human(d):
            who = "you"
        else:
            continue
        text = block_text((d.get("message") or {}).get("content")).strip() if who == "claude" else human_text(d)
        if text:
            out.append({"who": who, "text": text[:3000], "at": d.get("timestamp", "")})
    return out[-count:]


def agent_listing():
    try:
        raw = subprocess.run(["claude", "agents", "--json", "--all"], capture_output=True, text=True, timeout=20)
        data = json.loads(raw.stdout)
    except Exception:
        return None
    return data if isinstance(data, list) else None


def process_alive(session_id, listing):
    for a in listing:
        if not isinstance(a, dict):
            continue
        if a.get("sessionId") == session_id or (a.get("id") and session_id.startswith(str(a["id"]))):
            return True
    return False


def session_facts(session_id, warnings):
    empty = {"id": session_id, "alive": False, "asking": False, "asked_at": None, "snippet": "", "last_activity": None, "recent": [], "transcript": None}
    if not session_id:
        return empty, None
    listing = safe(warnings, "claude agents", agent_listing)
    alive = None if listing is None else process_alive(session_id, listing)
    if alive is None:
        warnings.append("claude agents unavailable (needs a newer Claude Code); liveness unknown")
    empty["alive"] = alive
    path = find_transcript(session_id)
    if not path:
        return empty, None
    state = safe(warnings, "transcript state", transcript_state, path, fallback={})
    recent = safe(warnings, "recent messages", recent_messages, path, fallback=[])
    facts = {**empty, **state, "last_activity": mtime(path), "recent": recent, "transcript": path}
    return facts, path


ID_TOKEN = re.compile(r"[A-Za-z#]*(?:-\d[\w.]*|[\w.]+)")
ID_RANGE = re.compile(r"([A-Za-z#]*)(\d+)\s*(?:-|\.\.|\bto\b)\s*([A-Za-z#]*)(\d+)")


def label_for(token, known):
    if token in known:
        return token
    return known.get(token.upper(), token)


def description_labels(desc, known):
    prefix = re.match(r"\s*([^:]{1,120}):", desc or "")
    if not prefix:
        return []
    tokens = [t.strip() for t in prefix.group(1).split(",")]
    if not all(ID_RANGE.fullmatch(t) or ID_TOKEN.fullmatch(t) for t in tokens):
        return []
    return [label_for(t, known) for token in tokens for t in range_ids(token)]


def range_ids(token):
    r = ID_RANGE.fullmatch(token)
    if not r:
        return [token]
    form, a, b = r.group(1), int(r.group(2)), int(r.group(4))
    if not 0 < b - a <= 50:
        return [f"{form}{a}"]
    return [f"{form}{n}" for n in range(a, b + 1)]


def implements(desc):
    body = re.sub(r"^\s*[^:]{1,120}:\s*", "", desc or "")
    return not re.match(NON_IMPLEMENTING, body, re.I)


def active_subagents(transcript, item_ids):
    if not transcript:
        return []
    folder = os.path.join(os.path.splitext(transcript)[0], "subagents")
    if not os.path.isdir(folder):
        return []
    known = {i: i for i in item_ids}
    known.update({i.upper(): i for i in item_ids})
    out = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".meta.json"):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                meta = json.load(f)
            if not isinstance(meta, dict):
                continue
        except (OSError, ValueError):
            continue
        agent = name[: -len(".meta.json")]
        log = os.path.join(folder, f"{agent}.jsonl")
        finished = bool(meta.get("finished"))
        if time.time() - (mtime(log) or 0) > (FIXER_FINISHED_SEC if finished else FIXER_ACTIVE_SEC):
            continue
        desc = meta.get("description", "") or ""
        try:
            with open(log, "rb") as fh:
                fh.seek(max(0, os.path.getsize(log) - 4000))
                cancelled = not finished and b"[Request interrupted" in fh.read()
        except OSError:
            cancelled = False
        out.append({"id": agent, "labels": description_labels(desc, known), "description": desc[:80],
                    "implements": implements(desc), "since": mtime(log), "finished": finished, "cancelled": cancelled, "log": log})
    return out


def worktrees(folder, item_ids):
    out = []
    if not folder or not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        p = os.path.join(folder, name)
        if not os.path.exists(os.path.join(p, ".git")):
            continue
        branch = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=p).strip()
        log = sh("git", "log", "-1", "--format=%h%x09%ct%x09%s", cwd=p).strip().split("\t")
        dirty = len([l for l in sh("git", "status", "--porcelain", cwd=p).splitlines() if l.strip()])
        try:
            pushed = subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", "@{upstream}"], cwd=p, capture_output=True, timeout=20).returncode == 0
        except Exception:
            pushed = False
        words = set(re.split(r"[^A-Za-z0-9]+", f"{branch} {name}".lower()))
        item = next((i for i in item_ids if i.lower() in words), None)
        out.append({
            "path": p, "branch": branch, "item": item,
            "head": log[0] if log else "",
            "at": int(log[1]) if len(log) > 1 and log[1].isdigit() else None,
            "subject": log[2][:80] if len(log) > 2 else "",
            "dirty": dirty, "pushed": pushed,
            "active": dirty > 0 or (mtime(p) or 0) > time.time() - WORKTREE_ACTIVE_SEC,
        })
    return sorted(out, key=lambda w: w["at"] or 0, reverse=True)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_items(state, kinds, warnings):
    items = state.get("items")
    if not isinstance(items, list):
        return
    for item in items:
        if not isinstance(item, dict):
            continue
        ident = item.get("id", "?")
        if item.get("stage") not in STAGES:
            warnings.append(f"{ident}: unknown stage '{item.get('stage')}'")
            item["unknown_stage"] = item.get("stage")
            item["stage"] = "new"
        if item.get("kind") not in kinds:
            warnings.append(f"{ident}: unknown kind '{item.get('kind')}'")


BATCH_STAGES = ("ready", "shipping", "shipped")
BATCH_STATES = ("collecting", "ready", "shipping", "shipped")
FINISHED_STAGES = ("closed", "shipped", "accepted", "rejected")
TOPIC_MAX = 16


def contract(state, config, subagents):
    out = []
    if not isinstance(state, dict):
        return out

    def add(rule, ref, text):
        out.append({"rule": rule, "ref": str(ref)[:20], "text": text})

    kinds = config.get("kinds") or {}
    shorts = [k.get("short") for k in kinds.values() if isinstance(k, dict) and k.get("short")]
    stages = STAGES if config.get("batches") else tuple(s for s in STAGES if s not in BATCH_STAGES)
    items = [i for i in state.get("items") or [] if isinstance(i, dict) and i.get("id") is not None]
    stage_of = {str(i["id"]): i.get("stage") for i in items}
    batches = [b for b in state.get("batches") or [] if isinstance(b, dict) and b.get("id") is not None]
    batch_ids = {str(b["id"]) for b in batches}

    def item_of(about):
        s = str(about)
        if s in stage_of:
            return s
        for ident in stage_of:
            for short in shorts:
                label = ident if ident.startswith(short) else f"{short}{ident}"
                if f"{short}{s}" in (ident, label):
                    return ident
        return None

    def looks_like_id(about):
        return any(re.fullmatch(rf"{re.escape(short)}\d[\w.]*", about) for short in shorts)

    for i in items:
        ident = str(i["id"])
        if i.get("stage") not in stages:
            add("stage", ident, f"stage '{i.get('stage')}' is not a canonical stage")
        if i.get("kind") not in kinds:
            add("kind", ident, f"kind '{i.get('kind')}' is not in the config")

    asked = set()
    for key in ("working_on", "waiting_on_user"):
        for e in state.get(key) or []:
            about = e.get("about") if isinstance(e, dict) else None
            if not isinstance(about, str) or not about.strip():
                ref = (e.get("id") or e.get("item") or e.get("what") or "?") if isinstance(e, dict) else e
                add("ref", ref, f"{key} entry is not {{\"about\": <id or topic>, ...}}")
                continue
            ident = item_of(about)
            if ident is None:
                batch = re.fullmatch(r"batch-(.+)", about)
                if batch and batch.group(1) not in batch_ids:
                    add("ref", about, f"{key} about names no batch")
                elif not batch and looks_like_id(about):
                    add("ref", about, f"{key} about names no item")
                elif not batch and len(about) > TOPIC_MAX:
                    add("ref", about, f"{key} about names no item and is longer than a {TOPIC_MAX}-char topic")
                continue
            if key == "working_on" and stage_of[ident] in FINISHED_STAGES:
                add("agree", ident, f"still in working_on but the item is {stage_of[ident]}")
            if key == "waiting_on_user":
                asked.add(ident)
                if stage_of[ident] != "waiting_on_user":
                    add("agree", ident, f"waiting_on_user asks about it but the item is {stage_of[ident]}")
    for ident, stage in stage_of.items():
        if stage == "waiting_on_user" and ident not in asked:
            add("agree", ident, "item is waiting_on_user but no waiting_on_user entry is about it")

    for b in batches:
        bid = str(b["id"])
        if b.get("state") not in BATCH_STATES:
            add("batch", f"batch-{bid}", f"batch state '{b.get('state')}' is not collecting, ready, shipping or shipped")
        members = []
        for ref in b.get("items") or []:
            ident = item_of(ref)
            if ident is None:
                add("batch", f"batch-{bid}", f"batch item '{ref}' is not an item")
            elif ident not in members:
                members.append(ident)
        members += [str(i["id"]) for i in items if str(i.get("batch")) == bid and str(i["id"]) not in members]
        for ident in members:
            if b.get("state") == "shipped" and stage_of[ident] != "shipped":
                add("agree", ident, f"batch {bid} is shipped but the item is {stage_of[ident]}")
            elif b.get("state") != "shipped" and stage_of[ident] == "shipped":
                add("agree", ident, f"item is shipped but batch {bid} is {b.get('state')}")

    for f in subagents:
        if f.get("finished") or f.get("cancelled"):
            continue
        desc = f.get("description") or ""
        head = re.match(r"\s*([^:]{1,120}):", desc)
        tokens = [t.strip() for t in head.group(1).split(",")] if head else []
        ids = tokens and all(ID_RANGE.fullmatch(t) or re.fullmatch(r"[A-Za-z#]*[\d][\w.]*", t) for t in tokens)
        topic = head and len(head.group(1).strip()) <= TOPIC_MAX
        if not (ids or topic):
            add("prefix", desc.strip() or "?", "subagent description does not start with '<ID>, <ID>: ', '<ID>-<ID>: ' or '<topic>: '")

    session = state.get("session") if isinstance(state.get("session"), dict) else {}
    missing = [k for k in ("id", "peer") if not session.get(k)]
    if missing:
        add("session", "session", f"state has no session {' or '.join(missing)}")
    return out


def check_summary(rollup):
    results = [(c.get("conclusion") or c.get("state") or "").upper() for c in rollup or []]
    passed = sum(r in ("SUCCESS", "NEUTRAL", "SKIPPED") for r in results)
    failed = sum(r in ("FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED") for r in results)
    return {"passed": passed, "failed": failed, "running": len(results) - passed - failed}


def read_pr_cache(path):
    try:
        cache = load_json(path)
    except (OSError, ValueError):
        return {}
    return cache if isinstance(cache, dict) else {}


def write_pr_cache(path, cache):
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f)
        os.replace(tmp, path)
    except OSError:
        pass


def fetch_pr(repo, number):
    try:
        raw = subprocess.run(["gh", "pr", "view", str(number), "--repo", repo, "--json", "state,mergeable,statusCheckRollup,url"],
                             capture_output=True, text=True, timeout=20)
        data = json.loads(raw.stdout)
        if raw.returncode != 0 or not isinstance(data, dict):
            return None
    except Exception:
        return None
    return {"state": data.get("state"), "mergeable": data.get("mergeable"),
            "checks": check_summary(data.get("statusCheckRollup")),
            "conflicts": data.get("mergeable") == "CONFLICTING", "url": data.get("url")}


def fresh(entry, now):
    pr = entry.get("pr") or {}
    return pr.get("state") in PR_FINAL or now - (entry.get("at") or 0) < PR_CACHE_SEC


def fetch_prs(config, state, cache_path=None):
    repo = (config.get("batches") or {}).get("pr_repo")
    if not repo:
        return None, True
    if state is None:
        return None, False
    cache = read_pr_cache(cache_path) if cache_path else {}
    prs, ok, changed, now = {}, True, False, time.time()
    for batch in state.get("batches") or []:
        number = batch.get("pr") if isinstance(batch, dict) else None
        if not number:
            continue
        key = f"{repo}#{number}"
        entry = cache.get(key) if isinstance(cache.get(key), dict) else None
        if entry and (batch.get("state") == "shipped" or fresh(entry, now)):
            prs[str(number)] = entry.get("pr")
            continue
        if batch.get("state") == "shipped":
            continue
        pr = fetch_pr(repo, number)
        if pr is None:
            if entry:
                prs[str(number)] = entry.get("pr")
            else:
                ok = False
            continue
        prs[str(number)] = pr
        cache[key] = {"at": now, "pr": pr}
        changed = True
    if changed and cache_path:
        write_pr_cache(cache_path, cache)
    return prs, ok


def resolve(config_dir, path):
    return os.path.join(config_dir, os.path.expanduser(path))


def snapshot(config_path):
    config_path = os.path.abspath(config_path)
    config_dir = os.path.dirname(config_path)
    warnings = []
    config, state, state_ok, state_error = {}, None, False, None
    try:
        config = load_json(config_path)
        if not isinstance(config, dict):
            raise ValueError("config is not an object")
    except Exception as e:
        config, state_error = {}, f"config: {e}"
    if config:
        try:
            state = load_json(resolve(config_dir, config.get("state") or "ops-state.json"))
            if not isinstance(state, dict):
                raise ValueError("state is not an object")
            state_ok = True
        except Exception as e:
            state, state_error = None, str(e)
    written = safe(warnings, "state copy", copy.deepcopy, state)
    if state:
        safe(warnings, "normalize", normalize_items, state, config.get("kinds") or {}, warnings)
    session_id = ((state or {}).get("session") or {}).get("id") if isinstance((state or {}).get("session"), dict) else None
    if state_ok and not session_id:
        warnings.append("state has no session id")
    empty_session = {"id": session_id, "alive": None, "asking": False, "asked_at": None, "snippet": "", "last_activity": None, "recent": [], "transcript": None}
    session, transcript = safe(warnings, "session facts", session_facts, session_id, warnings, fallback=(empty_session, None))
    item_ids = [i["id"] for i in (state or {}).get("items") or [] if isinstance(i, dict) and i.get("id")] if isinstance((state or {}).get("items"), list) else []
    prs, prs_ok = safe(warnings, "prs", lambda: fetch_prs(config, state, cache_path=os.path.join(config_dir, PR_CACHE_FILE)), fallback=(None, False))
    subagents = safe(warnings, "subagents", active_subagents, transcript, item_ids, fallback=[])
    worktree_list = safe(warnings, "worktrees", lambda: worktrees(resolve(config_dir, config["worktrees"]), item_ids) if config.get("worktrees") else [], fallback=[])
    return {
        "at": int(time.time()),
        "config": config,
        "config_dir": config_dir,
        "state": state,
        "state_ok": state_ok,
        "state_error": state_error,
        "warnings": warnings,
        "session": session,
        "contract": safe(warnings, "contract", contract, written, config, subagents, fallback=[]),
        "subagents": subagents,
        "worktrees": worktree_list,
        "prs": prs,
        "prs_ok": prs_ok,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    warnings = []
    snap = safe(warnings, "snapshot", snapshot, args.config, fallback={
        "at": int(time.time()), "config": {}, "config_dir": os.path.dirname(os.path.abspath(args.config)), "state": None,
        "state_ok": False, "state_error": None, "session": None, "contract": [], "subagents": [], "worktrees": [], "prs": None, "prs_ok": False})
    snap["warnings"] = snap.get("warnings", []) + warnings
    json.dump(snap, sys.stdout, default=str)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
