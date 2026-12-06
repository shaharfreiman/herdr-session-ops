# Session ops

An ops panel beside a Claude Code session that juggles many items (review comments, bugs, tasks), subagents, watcher sessions and release batches. OPS lists what is waiting on the person, what is being worked on and every item's stage; WORLD plays the same session out as a pixel-art world (bar, zoo, lab, critters, haunted hotel) where every guest is an item, every cook is a subagent and the bus is the next release. Clicking an item opens a window with a read-only Claude to ask about it. A skill sets it up per session: it writes a small config, and adds a rule that makes the session keep a state file current.

![Session ops](preview.png)

## Installing it (for the agent doing it)

It is three mods and one Claude Code skill, installed together:

- `mods/session-ops`, `mods/session-ops-ask`, `mods/session-ops-room` go to `~/.config/herdr-app/mods/` under exactly these names.
- `skill/session-ops` goes to `~/.claude/skills/session-ops`.

Follow "Layouts and mods other people made" in `~/.config/herdr-app/AGENTS.md`, with one change: do not rename. The panel finds its files at `mods/session-ops/...` and opens the other two by name, so if any of the three names or the skill folder is taken, stop and ask the person instead. `./install.sh` in a checkout does all of it (it refuses to overwrite without `--force`, refuses without `herdr-app`, and runs `herdr-app check` on each mod); copying by hand is the same. No `keys.json`, nothing added to the layout; the palette gets "session ops".

Before adding, tell the person what it runs and reads:

- `python3`: the panel runs `mods/session-ops/collect.py` every 5 seconds. It reads the session's config and state file in their project, the session's transcripts under `~/.claude/projects/`, and runs `claude agents --json --all` to see if the session is alive.
- `claude`: the item window answers questions with headless turns, `claude -p --model sonnet --tools Read,Grep,Glob --allowedTools Read,Grep,Glob --strict-mcp-config` (plus `ListAgents,SendMessage` so it can pass a change request to the orchestrator), with the transcript folders added read-only by `--add-dir`. A button action with a follow-up message tells the session through `claude -p --model haiku --allowedTools ListAgents,SendMessage`. These reach the Anthropic API like any Claude Code run.
- `gh`: only if a project ships batches through PRs (`batches.pr_repo` in its config); read-only `gh pr view`, plus whatever button commands the person approves at setup (such as `gh pr merge`).
- `git`: only if a project's config names a `worktrees` folder; read-only status of each worktree.
- `node`: only for running the tests.

Nothing appears until the person sets up a session: in that Claude Code session they say "set up session-ops for this session".

## Updating it (for the agent doing it)

1. Find the installed copy: `~/.config/herdr-app/mods/session-ops` (its `mod.json` has `"title": "session ops"`). If it is a symlink, it is a development install: `git pull` in the checkout it points to, run `npm run reload` there, and stop.
2. Take the latest release's tag from the GitHub repo it came from (`/releases/latest`), and read its notes and every file of `mods/` and `skill/` at that tag.
3. Replace the three mod folders and the skill folder in place: delete each and copy the new one under the same name. Nothing of the person's lives in them. Their per-project files stay where they are and are never touched: `<project>/.session-ops/<name>/` (config, state file, `bugs/`), the rule in the project's `CLAUDE.md` or memory, and Herdr's stored chats under `~/.config/herdr-app/data/session-ops*`.
4. Run `herdr-app check` on each of the three folders. All must pass. If the release notes change the rule text, offer to rerun the skill's setup for each session; do not edit their `CLAUDE.md` yourself.

## What you see

**The panel** is a pane split beside the session's own pane, on the theme's `chrome`, 12px side padding, 12.5px text, scrolling.

- **Header**: the session's display name (14px semibold); an OPS | WORLD toggle (10.5px, rounded 5px border, the active one on `accent`); on the right ◀ and ▶ (move the pane) and a Refresh chip that reads "Refreshing…" in `accent` while it runs.
- Under it, "updated HH:MM:SS" (11px, `dim`), then a warnings box when there is something to say (collector failed, state unreadable since a time, GitHub query failed, other warnings), in `ansi1`/`ansi3` on `background`.
- **Badges** (PxPlus IBM VGA 8×16, 11px): `▸ RULES · N ISSUES` (red on `#3a0f14`, border `#ff6b7a`) when the state file breaks the rule; `▸ SIM · N ISSUES` (amber on `#2e2208`, border `#ffb84a`) when the world disagrees with the state file. Each opens a list of up to 12 lines `rule · ref: text`.

**OPS** shows the config's sections in its order, each with an uppercase 10.5px `dim` title, a ▾/▸ fold and a count on the right:

- WAITING ON YOU: one row per question (`<about>: <question>` and how long ago in `blocked`), the session's own pending question, and PRs that are ready to merge, failing checks or conflicting. "Nothing waiting on you" in `done` when empty.
- WORKING ON: groups Session (what the orchestrator is doing, by `about`) and Subagents (labels from their description prefix, description, age; `done` when finished, `ansi1` when cancelled).
- BATCHES: cards (7px radius) with the batch name, PR number, state chip, member items, PR status and check counts, and the approved buttons. Shipped ones fold by default.
- ITEMS: one group per kind, rows with the label (`short` + id), title and a stage chip colored by stage (`blocked` waiting on you, `working` in progress or delegated, `done` done locally or ready, `accent` shipping, `dim` finished). Finished items fold into their own group.
- SESSIONS: the orchestrator's liveness (active, idle, waiting for you, not running, unknown); clicking shows its recent messages.
- SOURCES: each watcher with what it brings and when it last reported, a red "stale" chip past its `stale_min`.
- ACTIONS: the buttons the person approved that apply now.

**WORLD** shows a row of world buttons (BAR, ZOO, LAB, CRITTERS, HAUNTED HOTEL; the current one `#2f6fdb`) and `? GUIDE` in amber, the badges, then the map scaled to the pane (at least 1.2×), then a 4-line log in the DOS font, yellow first line, on `#0000aa` with a `#aaaaaa` border. On the map every tracked item is a character with a tag: red (`#b01c18`) for kinds with `look: "a"`, blue (`#1a5cb0`) for `look: "b"`, amber (`#e0a020`) for orchestrator tasks that are not items. A blinking tag with a `!` is waiting on the person. The bar: the bartender is the orchestrator, cooks in the kitchen are subagents, guests at tables are new, a guest holding a drink is done locally, the bus at the stop is the open batch (a `#<pr> ▸` tab, green `GO? ▸` when mergeable), the promoter and taxi driver are watchers, the door is where rejected items get thrown out. The other worlds map the same roles to their own cast. A `SHOW ALL · N` button sits on the accepted residents' area when there are any.

**The item window** is a frameless dialog, 45% × 60% of the window, in the world's colors with a 2px accent frame: a 54px paper (`#fff4d6`) title bar with the item's sprite, its tag, its kind in caps, "ASK THE <WORLD>" and `✕ CLOSE`; then ABOUT THIS ITEM (stage, status, decision, where, link, handled by, waiting on you, batch: whatever the state has, on a `#0000aa` log box), WHAT THIS IS (a short summary Claude writes when the window opens), ASK (the conversation), and an input with SEND at the bottom.

**The room window** is a 70% × 80% dialog: "ACCEPTED", the count and "living in the <world>" in a 40px header with `✕ close`, then a wrap of 168px cards (sprite, tag, title) for every accepted item.

## How it behaves

- Opened only by the skill, with `pane.split {direction, pane, mod: "session-ops", props: {config}}` next to the session's pane. Opened from the palette with no config, it says to set it up with the skill.
- Every 5 seconds and whenever the state file's folder changes, it runs `collect.py --config <config>`, which returns the config, the state, whether the session is alive and asking, its subagents (from transcripts), PR states, worktrees, and the `contract` list. An unreadable state file keeps the last good one on screen with a warning.
- **The state file contract** (`ops-state.json`, written only by the orchestrator, atomically): `items` (each `{id, kind, title, stage, batch?, link?, note?, source?}`), `working_on` and `waiting_on_user` (each `about` an item id, `batch-<id>` or a topic of at most 16 characters), `batches` (`{id, items, state: collecting|ready|shipping|shipped, pr?}`), `sources` (`{name, last_report, ok}`), `session` (`{id, peer}`). Stages are exactly `new waiting_on_user in_progress delegated done_local ready shipping shipped accepted rejected closed`. An item at `waiting_on_user` has a matching entry and the reverse; subagent descriptions start with `<ID>: `. Each break becomes a RULES line (`stage`, `kind`, `prefix`, `ref`, `agree`, `batch`, `session`).
- **The skill flow**: find the session (its id and SendMessage name from `claude agents --json --all`, its pane from `herdr-app ls`), read how it works, decide kinds, stages, batches, sources, actions and the guide text, show the person one approval message and wait. Only after their OK: exclude `.session-ops/` in the repo's `info/exclude`, write the config and first state, validate with `collect.py`, add the rule to `CLAUDE.md` (or memory when that file is shared), send the rule to the running session, open the panel with `scripts/open_panel.sh`, verify. Then it offers the optional bug-hunter watcher.
- Clicking an item row, a waiting row or a character opens its item window (one at a time). The first turn summarizes; later turns resume the same headless Claude session. Chats are saved per item under `data/session-ops-ask/chats.json`. Esc or `✕ CLOSE` closes it.
- `SHOW ALL` opens the room window; clicking a card closes it and opens that item's window.
- Buttons need a second click within 6 seconds ("Click again"). The command runs in the config's folder (2-minute limit); a `then_tell_session` message is then sent to the session's `peer`. A `{pr}` that is not a number, or an `{id}` that is not a plain id, blocks the button.
- ◀ ▶ run `pane.swap` on the panel's own pane. The mode, folds, world and bus-panel state are kept in `localStorage` per config.
- `? GUIDE` dims the map except one highlighted area and steps through it (`◀ BACK`, `NEXT ▶`, `DONE`), first "THIS PROJECT" with the config's `guide.flow`.
- The world ticks every 1.2 seconds and audits itself against the state each second; disagreements become SIM lines.

## Built from

- `mods/session-ops/main.js`: the panel view. Herdr: `exec`, `theme`, `home`, `appHome`, `notify`, `watchFolder`, `checking`, `props`, `panes`, `focused`, `run` (`pane.swap`), `openOverlay`, `closeOverlay`.
- `mods/session-ops/collect.py`: the collector and the contract checks; `actions/ask.js` builds the item window's card and `claude` argv; `actions/notify_session.py` tells the session; `actions/placeholders.js` fills and vets button commands.
- `mods/session-ops/sim/`: the world. `stage/engine.js` (entities, paths, ticks), `stage/nav.js`, `sync.js` (state to world), `audit.js` (SIM checks), `render.js` (map, badges, bus panel, guide, room spec), `themes.js` and `themes/<world>/` (`world.js`, `grid.js`, `sprites/*.svg`, `world.png`, `hd/`; the `*.py` files regenerate the art).
- `mods/session-ops/tools/audit_cli.mjs`: the same audit, headless, for the bug-hunter watcher.
- `mods/session-ops-ask/`: the item window (`main.js`) and its chat (`chat.js`). `mods/session-ops-room/main.js`: the room window. Both are `"place": "none"` dialogs opened with `openOverlay`.
- `skill/session-ops/`: `SKILL.md`, `templates/` (config, example state, the rule, the bug-hunter brief), `scripts/open_panel.sh`.
- Font: PxPlus IBM VGA 8×16 (CC BY-SA 4.0), in each mod's `fonts/`.
- Tests: `mods/session-ops/tests/` (`*.mjs` take the mod folder as their argument and stub the Herdr modules through `tests/host/`; `test_*.py` are unittest; `check_panel.py` renders the panel and both windows through `herdr-app check --print-spec`). `npm test` runs them all.

## Watch out

- The three folder names are load-bearing: art paths are `mods/session-ops/sim/...` relative to Herdr's home, and the windows are opened as `session-ops-ask` and `session-ops-room`. The tests also find the two window mods as sibling folders.
- The panel is only as true as the state file. It never reads ledgers or prose; if the session stops following the rule, the RULES badge is the signal.
- Herdr reads mod files through a symlink but doesn't watch it: after editing a `--link` install, run `npm run reload`.
- Liveness needs `claude agents --json --all` (a recent Claude Code); without it the panel shows liveness as unknown.
- Mod panes do not appear in `herdr-app ls`.
- The skill never creates spaces or tabs and never focuses the panel; `space.new` switches the person's screen.
- The panel sends nothing to Slack or any outside service besides what the person's own button commands do.

## Done when

- `herdr-app check` passes on all three mods and `npm test` passes.
- The palette entry "session ops" opens a pane that says to set it up with the skill.
- After "set up session-ops for this session" and an OK, a pane opens beside the session showing its items, with no RULES badge.
- Asking the session to move one item to another stage moves its row (and its character in WORLD) within a few seconds.
- Clicking an item opens the item window, which summarizes the item and answers a question.
