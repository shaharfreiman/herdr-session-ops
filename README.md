# herdr-session-ops

A [Herdr](https://herdr.dev) ops panel for a Claude Code session that juggles many items, subagents, watchers or release batches: what is waiting on you, what is being worked on, and every item's stage.
Flip it to WORLD and the same session plays out as a pixel-art bar, zoo, lab, critter healing center or haunted hotel, where every guest is an item and every cook is a subagent.

[![session-ops demo](docs/demo.gif)](docs/demo.mp4)

▶ [Watch the full 50-second demo](docs/demo.mp4)

## Install

Needs the Herdr desktop app, a recent Claude Code and `python3`.

In Herdr, give your agent this:

> Read ~/.config/herdr-app/AGENTS.md, then add this mod: https://github.com/shaharfreiman/herdr-session-ops

It follows [`RECIPE.md`](RECIPE.md). Or by hand:

```sh
git clone https://github.com/shaharfreiman/herdr-session-ops && cd herdr-session-ops
./install.sh          # copies; ./install.sh --link symlinks to this checkout, --force replaces an existing install
```

This installs three mods (`session-ops`, `session-ops-ask`, `session-ops-room`) into `~/.config/herdr-app/mods` and the `session-ops` skill into `~/.claude/skills`.

## Use

In the Claude Code session you want to watch, say **"set up session-ops for this session"**. The skill reads how the session works, shows you the setup and the rule it will add to the session's instructions, and writes nothing until you say OK. Then the panel opens beside that session.

- **OPS**: Waiting on you, Working on (the session and its subagents), Batches, Items by kind and stage, Sessions, Sources (watchers) and Actions you approved. Section headers fold.
- **WORLD**: pick a world; red and blue tags are items, amber tags are orchestrator tasks, a blinking tag is waiting on you.
- **Click someone** (or any item row) to open its window: what the panel knows about it, a short summary, and a read-only Claude you can ask about it. It can pass a change request to the orchestrator but never makes changes itself.
- **? GUIDE** walks through the world, starting with how items move through your project.
- **◀ ▶** in the header move the panel left or right.
- **RULES · N ISSUES** means the session's state file breaks the rule; **SIM · N ISSUES** means the world view disagrees with the state file. Click either to see the list.
- Optional: after setup, the skill offers a **bug-hunter** watcher that runs the same checks in the background and writes reproduced panel bugs with proposed patches to `<project>/.session-ops/<name>/bugs/`. It never applies them.

## Develop

`npm test` runs every suite (node tests, Python unittest, and `check_panel.py`, which renders the panel through `herdr-app check`). With a `--link` install, run `npm run reload` after edits (Herdr doesn't watch through the symlink).

The code is MIT. The bundled PxPlus IBM VGA font is CC BY-SA 4.0 (see `fonts/LICENSE-PxPlus.txt` in each mod).
