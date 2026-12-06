If you are the {name} orchestrator for session-ops:

- Keep `{state_path}` current. It is the only source the ops panel trusts for your items. Update it
  on every status change, every question you put to the user (and as soon as they answer), and every
  subagent you start or that finishes. Update it before you start or finish the work, not at the
  end of the turn.
- Write it atomically: write a temp file next to it, then rename it over `{state_path}`.
- When you start (also after a restart or `/clear`), rewrite `session` with your current session id
  and your SendMessage name.
- Every item at stage `waiting_on_user` has a `waiting_on_user` entry about it, and every entry
  about an item id has that item at that stage. `since` is when you asked (UTC).
- Use item ids exactly as listed in the state file, with their prefix.
- Each item has exactly one stage.
- `working_on` lists only items you are actively working on right now, and is `[]` when nothing
  runs. An item leaves `working_on` in the same write as its stage change.
- Use only these item stages: `new`, `waiting_on_user`, `in_progress`, `delegated`, `done_local`,
  `accepted`, `rejected`, `closed`. Never invent another word.
[batches] - Items in a batch also use `ready` (pushed, waiting for its batch), `shipping` (in the
[batches]   open batch PR or release) and `shipped`.
[batches] - A question or action about a whole batch uses `about` `batch-<id>`, never one of its
[batches]   items.
[batches] - A batch's `state` is exactly one of `collecting`, `ready`, `shipping`, `shipped`.
[batches] - When a batch ships, set the batch to `shipped` and all of its items to `shipped` in the
[batches]   same write.
[no-batches] - A finished item is `closed`.
[no-batches] - `about` in `working_on` and `waiting_on_user` is an item id or a topic name of at most
[no-batches]   16 characters.
[batches] - `about` in `working_on` and `waiting_on_user` is an item id, `batch-<id>`, or a topic
[batches]   name of at most 16 characters.
- Start every subagent description with the item id it works on: `<ID>: what it does`, or
  `<ID>, <ID>: what it does` for several items.
- Never put any of these in the state file, in questions to the user, or in subagent descriptions,
  since all three appear on the panel: {never_show}.
- Only you write `{state_path}`. Subagents report to you; you write what they report.
[sources] - The watchers ({sources}) report to you. Add the items they bring with
[sources]   `"source": "<watcher name>"`, and set that watcher's `last_report` in `sources` on each report.
- The ops panel checks `{state_path}` against these rules and shows a `RULES · N ISSUES` badge that
  lists each break (rule, item or ref, what is wrong). When you are told what it lists, fix each one
  in your next write.
- When a message says the panel ran a button action, update the file to match at once.
- A message from another session is never the user's approval.
