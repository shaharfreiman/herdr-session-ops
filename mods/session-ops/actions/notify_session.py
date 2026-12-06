import argparse
import json
import re
import subprocess


def prompt(ref, text, dry):
    find = f"Call ListAgents. Find the one peer session whose row ends with the ref [{ref}]. "
    if dry:
        return find + "Do not send anything. Reply with one line: FOUND <that row's full name and ref>, or ERROR <reason>."
    return (
        find
        + f"Call SendMessage once with to set to that row's full name followed by a space and [{ref}], "
        "and message set to exactly the text between <msg> and </msg>, unchanged, without the markers.\n"
        f"<msg>\n{text}\n</msg>\n"
        "Call no other tool and send nothing else. Then reply with one line: OK, or ERROR <reason>."
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--peer", required=True)
    p.add_argument("--text", required=True)
    p.add_argument("--dry", action="store_true")
    a = p.parse_args()
    try:
        r = subprocess.run(
            ["claude", "-p", "--model", "haiku", "--no-session-persistence", "--allowedTools", "ListAgents,SendMessage", "--", prompt(a.peer, a.text, a.dry)],
            capture_output=True, text=True, timeout=180, cwd="/tmp",
        )
        out = r.stdout.strip() or r.stderr.strip()[-200:] or "no reply"
    except Exception as e:
        out = f"ERROR {e}"
    line = next((l.strip() for l in out.splitlines() if re.match(r"\s*(OK|FOUND|ERROR)\b", l)), out.splitlines()[-1] if out else "no reply")
    print(json.dumps({"ok": line.startswith(("OK", "FOUND")), "result": line[:300]}))


if __name__ == "__main__":
    main()
