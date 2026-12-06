import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import collect

FIX = os.path.join(HERE, "fixtures")


class CollectCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.projects = os.path.join(self.tmp, "projects")
        shutil.copytree(os.path.join(FIX, "projects"), self.projects)
        env = mock.patch.dict(os.environ, {"SESSION_OPS_PROJECTS": self.projects})
        env.start()
        self.addCleanup(env.stop)
        now = time.time()
        for base, _, files in os.walk(self.projects):
            for name in files:
                os.utime(os.path.join(base, name), (now, now))
        agents = mock.patch("collect.agent_listing", return_value=[{"id": "sess-1", "sessionId": "sess-1"}])
        self.agents = agents.start()
        self.addCleanup(agents.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def snap(self, name="config.json"):
        return collect.snapshot(os.path.join(FIX, name))

    def transcript(self):
        return os.path.join(self.projects, "-tmp-proj", "sess-1.jsonl")


class TestSnapshot(CollectCase):
    def test_reads_state_and_config(self):
        s = self.snap()
        self.assertIs(s["state_ok"], True)
        self.assertEqual(len(s["state"]["items"]), 2)
        self.assertEqual(s["config"]["name"], "fixture")
        self.assertEqual(s["config_dir"], FIX)
        self.assertEqual(s["warnings"], [])

    def test_malformed_state(self):
        s = self.snap("config_malformed.json")
        self.assertIsNone(s["state"])
        self.assertIs(s["state_ok"], False)
        self.assertTrue(s["state_error"])

    def test_unknown_stage_and_kind(self):
        s = self.snap("config_unknown.json")
        item = next(i for i in s["state"]["items"] if i["id"] == "C9")
        self.assertEqual(item["stage"], "new")
        self.assertIn("C9: unknown stage 'blocked'", s["warnings"])
        self.assertIn("C9: unknown kind 'bug'", s["warnings"])

    def test_session_from_state_file(self):
        s = self.snap()["session"]
        self.assertEqual(s["id"], "sess-1")
        self.assertIs(s["alive"], True)
        self.assertIsNotNone(s["last_activity"])
        self.assertIs(s["asking"], True)
        self.assertEqual(s["snippet"], "Should I merge batch 3?")
        self.assertEqual(s["asked_at"], "2026-12-02T10:05:00.000Z")

    def test_alive_follows_agents_list_not_transcript_age(self):
        old = time.time() - 7200
        os.utime(self.transcript(), (old, old))
        self.assertIs(self.snap()["session"]["alive"], True)
        self.agents.return_value = []
        self.assertIs(self.snap()["session"]["alive"], False)

    def test_agents_list_failure_gives_unknown_and_warning(self):
        self.agents.return_value = None
        s = self.snap()
        self.assertIsNone(s["session"]["alive"])
        self.assertIn("claude agents unavailable (needs a newer Claude Code); liveness unknown", s["warnings"])

    def append(self, *records):
        with open(self.transcript(), "a") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")

    def test_question_mid_turn_is_not_asking(self):
        with open(self.transcript(), "w") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-02T10:05:00.000Z", "message": {"content": [{"type": "text", "text": "Shall I go on?"}]}}) + "\n")
        self.assertIs(self.snap()["session"]["asking"], False)

    def test_turn_end_after_question_is_asking(self):
        with open(self.transcript(), "w") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-02T10:05:00.000Z", "message": {"content": [{"type": "text", "text": "Shall I go on?"}]}}) + "\n")
            f.write(json.dumps({"type": "system", "subtype": "turn_duration", "timestamp": "2026-12-02T10:05:01.000Z"}) + "\n")
        self.assertIs(self.snap()["session"]["asking"], True)

    def test_human_attachment_after_question_clears_asking(self):
        self.append({"type": "attachment", "timestamp": "2026-12-02T10:06:00.000Z", "attachment": {"origin": {"kind": "human"}, "prompt": "go ahead"}})
        s = self.snap()["session"]
        self.assertIs(s["asking"], False)
        self.assertEqual(s["recent"][-1], {"who": "you", "text": "go ahead", "at": "2026-12-02T10:06:00.000Z"})

    def test_command_markup_is_not_a_human_turn(self):
        self.append({"type": "user", "timestamp": "2026-12-02T10:06:00.000Z", "message": {"role": "user", "content": "<command-name>/clear</command-name>"}})
        s = self.snap()["session"]
        self.assertIs(s["asking"], True)
        self.assertNotIn("<command-name>", json.dumps(s["recent"]))

    def test_human_turn_after_question_clears_asking(self):
        self.append({"type": "user", "origin": {"kind": "human"}, "timestamp": "2026-12-02T10:06:00.000Z", "message": {"role": "user", "content": "yes"}})
        self.assertIs(self.snap()["session"]["asking"], False)

    def test_no_session_id(self):
        s = self.snap("config_nosession.json")
        self.assertIsNone(s["session"]["id"])
        self.assertIs(s["session"]["alive"], False)
        self.assertEqual(s["session"]["recent"], [])
        self.assertIsNone(s["session"]["transcript"])
        self.assertIn("state has no session id", s["warnings"])

    def test_recent_messages(self):
        recent = self.snap()["session"]["recent"]
        self.assertEqual([m["who"] for m in recent], ["you", "claude", "claude"])
        self.assertEqual(recent[0]["text"], "start the review")
        self.assertEqual(recent[2]["at"], "2026-12-02T10:05:00.000Z")

    def test_subagent_labels(self):
        subs = {s["id"]: s for s in self.snap()["subagents"]}
        self.assertEqual(subs["a1"]["labels"], ["C1", "RC2"])
        self.assertIs(subs["a1"]["implements"], True)
        self.assertEqual(subs["a2"]["labels"], ["C3"])
        self.assertIs(subs["a2"]["implements"], False)
        self.assertIs(subs["a1"]["finished"], False)
        self.assertIs(subs["a1"]["cancelled"], False)

    def test_session_carries_its_transcript_path(self):
        self.assertEqual(self.snap()["session"]["transcript"], self.transcript())

    def test_subagents_carry_their_transcript_path(self):
        folder = os.path.join(self.projects, "-tmp-proj", "sess-1", "subagents")
        subs = {s["id"]: s for s in self.snap()["subagents"]}
        self.assertEqual(subs["a1"]["log"], os.path.join(folder, "a1.jsonl"))
        self.assertEqual(subs["a2"]["log"], os.path.join(folder, "a2.jsonl"))

    def test_natural_language_colon_gives_no_labels(self):
        known = {"C1": "C1"}
        self.assertEqual(collect.description_labels("Fix the bug in foo: retry", known), [])
        self.assertEqual(collect.description_labels("C1, RC2: fix", known), ["C1", "RC2"])

    def test_bare_numbers_are_labels(self):
        self.assertEqual(collect.description_labels("41, 43: engine config", {}), ["41", "43"])
        self.assertEqual(collect.description_labels("1.2: x", {}), ["1.2"])

    def test_hyphenated_ids_are_labels(self):
        self.assertEqual(collect.description_labels("BUG-7: fix the crash", {}), ["BUG-7"])
        self.assertEqual(collect.description_labels("BUG-7, BUG-11: x", {}), ["BUG-7", "BUG-11"])
        self.assertEqual(collect.description_labels("bug-7: x", {"BUG-7": "BUG-7"}), ["BUG-7"])

    def test_id_range_expands_to_every_id(self):
        self.assertEqual(collect.description_labels("#60-#63: batch 11 review fixes", {}), ["#60", "#61", "#62", "#63"])
        self.assertEqual(collect.description_labels("60-62: x", {}), ["60", "61", "62"])
        self.assertEqual(collect.description_labels("C1..C3: x", {"C2": "C2"}), ["C1", "C2", "C3"])
        self.assertEqual(collect.description_labels("7 to 9: x", {}), ["7", "8", "9"])
        self.assertEqual(len(collect.description_labels("#60-#73: x", {})), 14)

    def test_reversed_or_huge_range_gives_first_id(self):
        self.assertEqual(collect.description_labels("#9-#3: x", {}), ["#9"])
        self.assertEqual(collect.description_labels("1-100: x", {}), ["1"])
        self.assertEqual(collect.description_labels("5-5: x", {}), ["5"])

    def test_comma_list_mixes_ranges(self):
        self.assertEqual(collect.description_labels("#1, #4-#6: x", {}), ["#1", "#4", "#5", "#6"])
        self.assertEqual(collect.description_labels("fix the range 1 to 3 now: x", {}), [])

    def test_id_in_description_body_is_not_a_label(self):
        known = {"RC6": "RC6", "C1": "C1"}
        desc = "compare-accepted: comparator accepted + RC6 and the rest"
        self.assertEqual(collect.description_labels(desc, known), [])

    def test_subagent_with_id_only_in_body_is_not_linked(self):
        folder = os.path.join(self.projects, "-tmp-proj", "sess-1", "subagents")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "a9.meta.json"), "w") as f:
            json.dump({"description": "compare-accepted: comparator accepted + RC6 and the rest"}, f)
        with open(os.path.join(folder, "a9.jsonl"), "w") as f:
            f.write("{}\n")
        subs = {s["id"]: s for s in self.snap()["subagents"]}
        self.assertEqual(subs["a9"]["labels"], [])

    def test_verb_needs_word_boundary(self):
        self.assertTrue(collect.implements("C1: checkpoint the loop"))
        self.assertFalse(collect.implements("C1: check the loop"))

    def test_state_read_failure_gives_no_prs(self):
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w") as f:
            json.dump({"state": os.path.join(FIX, "state_malformed.json"), "batches": {"pr_repo": "o/r"}}, f)
        with mock.patch("subprocess.run") as run:
            s = collect.snapshot(cfg)
        run.assert_not_called()
        self.assertIsNone(s["prs"])
        self.assertIs(s["prs_ok"], False)

    def test_no_batches_no_gh(self):
        with mock.patch("subprocess.run") as run:
            s = self.snap()
        run.assert_not_called()
        self.assertIsNone(s["prs"])
        self.assertIs(s["prs_ok"], True)
        self.assertEqual(s["worktrees"], [])

    def test_pr_fetch_when_repo_configured(self):
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w") as f:
            json.dump({"state": "state.json", "kinds": {"comment": {}, "rc": {}}, "batches": {"pr_repo": "o/r"}}, f)
        with open(os.path.join(self.tmp, "state.json"), "w") as f:
            json.dump({"items": [], "batches": [{"id": "3", "items": [], "state": "open", "pr": 41}, {"id": "4", "items": [], "state": "collecting"}]}, f)
        out = json.dumps({"state": "OPEN", "mergeable": "CONFLICTING", "url": "u", "statusCheckRollup": [{"conclusion": "SUCCESS"}, {"conclusion": "FAILURE"}, {"status": "IN_PROGRESS"}]})
        with mock.patch("subprocess.run") as run:
            run.return_value = mock.Mock(stdout=out, returncode=0)
            s = collect.snapshot(cfg)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args[0][0][:4], ["gh", "pr", "view", "41"])
        self.assertIs(s["prs_ok"], True)
        self.assertEqual(s["prs"]["41"], {"state": "OPEN", "mergeable": "CONFLICTING", "checks": {"passed": 1, "failed": 1, "running": 1}, "conflicts": True, "url": "u"})

    def test_pr_failure_marks_not_ok(self):
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w") as f:
            json.dump({"state": "state.json", "batches": {"pr_repo": "o/r"}}, f)
        with open(os.path.join(self.tmp, "state.json"), "w") as f:
            json.dump({"batches": [{"id": "3", "pr": 41}]}, f)
        with mock.patch("subprocess.run", side_effect=OSError):
            s = collect.snapshot(cfg)
        self.assertIs(s["prs_ok"], False)


class TestPrCache(CollectCase):
    OPEN = json.dumps({"state": "OPEN", "mergeable": "MERGEABLE", "url": "u", "statusCheckRollup": []})
    MERGED = json.dumps({"state": "MERGED", "mergeable": "UNKNOWN", "url": "u", "statusCheckRollup": []})

    def write(self, batches):
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w") as f:
            json.dump({"state": "state.json", "batches": {"pr_repo": "o/r"}}, f)
        with open(os.path.join(self.tmp, "state.json"), "w") as f:
            json.dump({"items": [], "batches": batches}, f)
        return cfg

    def gh(self, out, cfg, returncode=0):
        with mock.patch("subprocess.run") as run:
            run.return_value = mock.Mock(stdout=out, returncode=returncode)
            s = collect.snapshot(cfg)
        gh_calls = [c for c in run.call_args_list if c[0][0][:3] == ["gh", "pr", "view"]]
        return s, gh_calls

    def test_shipped_batch_is_not_fetched(self):
        cfg = self.write([{"id": "1", "state": "shipped", "pr": 40}, {"id": "2", "state": "ready", "pr": 41}])
        s, calls = self.gh(self.OPEN, cfg)
        self.assertEqual([c[0][0][3] for c in calls], ["41"])
        self.assertIs(s["prs_ok"], True)

    def test_second_call_within_a_minute_does_not_call_gh(self):
        cfg = self.write([{"id": "2", "state": "ready", "pr": 41}])
        _, first = self.gh(self.OPEN, cfg)
        s, second = self.gh(self.OPEN, cfg)
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(s["prs"]["41"]["state"], "OPEN")
        self.assertTrue(os.path.exists(os.path.join(self.tmp, ".pr-cache.json")))

    def test_open_pr_is_refetched_after_a_minute(self):
        cfg = self.write([{"id": "2", "state": "ready", "pr": 41}])
        self.gh(self.OPEN, cfg)
        with mock.patch("time.time", return_value=time.time() + 61):
            _, again = self.gh(self.OPEN, cfg)
        self.assertEqual(len(again), 1)

    def test_merged_pr_is_never_refetched(self):
        cfg = self.write([{"id": "2", "state": "shipping", "pr": 41}])
        self.gh(self.MERGED, cfg)
        with mock.patch("time.time", return_value=time.time() + 86400):
            s, again = self.gh(self.MERGED, cfg)
        self.assertEqual(again, [])
        self.assertEqual(s["prs"]["41"]["state"], "MERGED")

    def test_failed_fetch_keeps_cached_value(self):
        cfg = self.write([{"id": "2", "state": "ready", "pr": 41}])
        self.gh(self.OPEN, cfg)
        with mock.patch("time.time", return_value=time.time() + 61):
            s, calls = self.gh("", cfg, returncode=1)
        self.assertEqual(len(calls), 1)
        self.assertIs(s["prs_ok"], True)
        self.assertEqual(s["prs"]["41"]["state"], "OPEN")


class TestConfigPaths(CollectCase):
    def write_config(self, folder, cfg):
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        return path

    def test_relative_state_and_worktrees_resolve_from_config_dir(self):
        folder = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(folder, "wt"))
        with open(os.path.join(folder, "st.json"), "w") as f:
            json.dump({"items": [], "session": {"id": "sess-1"}}, f)
        cfg = self.write_config(folder, {"state": "st.json", "worktrees": "wt"})
        with mock.patch("collect.worktrees", return_value=[]) as wt:
            s = collect.snapshot(cfg)
        self.assertIs(s["state_ok"], True)
        self.assertEqual(wt.call_args[0][0], os.path.join(folder, "wt"))

    def test_home_state_and_worktrees_expand(self):
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, "wt"))
        with open(os.path.join(home, "st.json"), "w") as f:
            json.dump({"items": [], "session": {"id": "sess-1"}}, f)
        cfg = self.write_config(os.path.join(self.tmp, "elsewhere"), {"state": "~/st.json", "worktrees": "~/wt"})
        with mock.patch.dict(os.environ, {"HOME": home}), mock.patch("collect.worktrees", return_value=[]) as wt:
            s = collect.snapshot(cfg)
        self.assertIs(s["state_ok"], True)
        self.assertEqual(wt.call_args[0][0], os.path.join(home, "wt"))


if __name__ == "__main__":
    unittest.main()


CFG = {"kinds": {"comment": {"short": "#"}, "rc": {"short": "RC"}}, "batches": {"label": "Batch"}}


def clean_state(**over):
    state = {
        "working_on": [{"about": "C1", "what": "fixing"}, {"about": "flaky CI", "what": "reading runs"}],
        "waiting_on_user": [{"about": "RC2", "question": "accept?"}, {"about": "batch-3", "question": "merge?"}],
        "items": [
            {"id": "C1", "kind": "comment", "stage": "in_progress", "batch": "3"},
            {"id": "RC2", "kind": "rc", "stage": "waiting_on_user"},
            {"id": "C4", "kind": "comment", "stage": "ready", "batch": "3"},
            {"id": "C5", "kind": "comment", "stage": "shipped", "batch": "2"},
        ],
        "batches": [{"id": "3", "items": ["C1", "C4"], "state": "collecting"}, {"id": "2", "items": ["C5"], "state": "shipped"}],
        "session": {"id": "sess-1", "peer": "orch"},
    }
    state.update(over)
    return state


def item(state, ident):
    return next(i for i in state["items"] if i["id"] == ident)


def running(desc, finished=False, cancelled=False):
    return {"description": desc, "finished": finished, "cancelled": cancelled}


class TestContract(unittest.TestCase):
    def issues(self, state, config=CFG, subagents=()):
        return sorted((v["rule"], v["ref"]) for v in collect.contract(state, config, list(subagents)))

    def test_clean_state_has_no_issues(self):
        self.assertEqual(self.issues(clean_state(), subagents=[running("C1, RC2: fix"), running("C1-C4: fix"), running("flaky CI: look"), running("x", finished=True)]), [])

    def test_issue_has_rule_ref_and_text(self):
        state = clean_state()
        item(state, "C4")["stage"] = "blocked"
        [issue] = collect.contract(state, CFG, [])
        self.assertEqual(issue, {"rule": "stage", "ref": "C4", "text": "stage 'blocked' is not a canonical stage"})

    def test_unknown_stage(self):
        state = clean_state()
        item(state, "C4")["stage"] = "waiting"
        self.assertEqual(self.issues(state), [("stage", "C4")])

    def test_batch_stage_without_batches(self):
        state = clean_state(waiting_on_user=[{"about": "RC2", "question": "accept?"}], batches=[])
        for i in state["items"]:
            i.pop("batch", None)
        self.assertEqual(self.issues(state, {"kinds": CFG["kinds"]}), [("stage", "C4"), ("stage", "C5")])

    def test_unknown_kind(self):
        state = clean_state()
        item(state, "C4")["kind"] = "bug"
        self.assertEqual(self.issues(state), [("kind", "C4")])

    def test_entry_without_about_breaks_ref(self):
        state = clean_state(working_on=["C1", {"id": "C1", "what": "x"}, {"about": "C1", "what": "fixing"}])
        self.assertEqual(self.issues(state), [("ref", "C1"), ("ref", "C1")])

    def test_long_about_naming_no_item_breaks_ref(self):
        state = clean_state(waiting_on_user=[{"about": "RC2", "question": "q"}, {"about": "batch-3", "question": "q"}, {"about": "the bedrock auth code", "question": "q"}])
        self.assertEqual(self.issues(state), [("ref", "the bedrock auth cod")])

    def test_id_shaped_about_naming_no_item_breaks_ref(self):
        state = clean_state(working_on=[{"about": "C1", "what": "x"}, {"about": "RC9", "what": "x"}, {"about": "batch-7", "what": "x"}])
        self.assertEqual(self.issues(state), [("ref", "RC9"), ("ref", "batch-7")])

    def test_bare_number_about_resolves_through_the_kind_prefix(self):
        state = clean_state(items=[*clean_state()["items"], {"id": "#41", "kind": "comment", "stage": "in_progress"}], working_on=[{"about": "41", "what": "x"}])
        self.assertEqual(self.issues(state), [])

    def test_finished_item_in_working_on_breaks_agree(self):
        state = clean_state(working_on=[{"about": "C5", "what": "x"}])
        self.assertEqual(self.issues(state), [("agree", "C5")])

    def test_question_about_item_not_waiting_breaks_agree(self):
        state = clean_state(waiting_on_user=[{"about": "RC2", "question": "q"}, {"about": "C1", "question": "q"}])
        self.assertEqual(self.issues(state), [("agree", "C1")])

    def test_waiting_item_without_question_breaks_agree(self):
        state = clean_state(waiting_on_user=[])
        self.assertEqual(self.issues(state), [("agree", "RC2")])

    def test_shipped_batch_with_unshipped_item_breaks_agree(self):
        state = clean_state()
        state["batches"][1]["items"].append("C4")
        self.assertEqual(self.issues(state), [("agree", "C4")])

    def test_shipped_item_in_unshipped_batch_breaks_agree(self):
        state = clean_state()
        item(state, "C4")["stage"] = "shipped"
        self.assertEqual(self.issues(state), [("agree", "C4")])

    def test_unknown_batch_state(self):
        state = clean_state()
        state["batches"][0]["state"] = "pushed"
        self.assertEqual(self.issues(state), [("batch", "batch-3")])

    def test_unknown_batch_item(self):
        state = clean_state()
        state["batches"][0]["items"].append("C77")
        self.assertEqual(self.issues(state), [("batch", "batch-3")])

    def test_subagent_prefix(self):
        subs = [running("Fix the retry loop in the worker"), running("fix the retry loop now: x"), running("no prefix", cancelled=True), running("x", finished=True)]
        self.assertEqual(self.issues(clean_state(), subagents=subs), [("prefix", "Fix the retry loop i"), ("prefix", "fix the retry loop n")])

    def test_session_without_id_or_peer(self):
        self.assertEqual(self.issues(clean_state(session={"peer": "orch"})), [("session", "session")])
        self.assertEqual(self.issues(clean_state(session={"id": "s"})), [("session", "session")])
        self.assertEqual(self.issues(clean_state(session=None)), [("session", "session")])
        self.assertEqual(self.issues(clean_state()), [])

    def test_demo_cue_is_not_a_contract_issue(self):
        self.assertEqual(self.issues(clean_state(demo={"id": 1, "do": "open", "ref": "C1"})), [])

    def test_no_state_has_no_issues(self):
        self.assertEqual(collect.contract(None, CFG, []), [])


class TestSnapshotContract(CollectCase):
    def test_snapshot_checks_the_stage_as_written(self):
        s = self.snap("config_unknown.json")
        self.assertIn({"rule": "stage", "ref": "C9", "text": "stage 'blocked' is not a canonical stage"}, s["contract"])
        self.assertIn(("kind", "C9"), [(v["rule"], v["ref"]) for v in s["contract"]])
        self.assertEqual((item(s["state"], "C9")["stage"], item(s["state"], "C9")["unknown_stage"]), ("new", "blocked"))

    def test_clean_fixture_has_empty_contract(self):
        self.assertEqual(self.snap()["contract"], [])

    def test_contract_sees_running_subagents(self):
        folder = os.path.join(self.projects, "-tmp-proj", "sess-1", "subagents")
        with open(os.path.join(folder, "a9.meta.json"), "w") as f:
            json.dump({"description": "Fix the retry loop in the worker"}, f)
        with open(os.path.join(folder, "a9.jsonl"), "w") as f:
            f.write("{}\n")
        self.assertIn(("prefix", "Fix the retry loop i"), [(v["rule"], v["ref"]) for v in self.snap()["contract"]])


class TestOneBadSourceDegradesOnlyItsField(CollectCase):
    def raising(self, target, exc=RuntimeError("secret-value-123")):
        patch = mock.patch(target, side_effect=exc)
        patch.start()
        self.addCleanup(patch.stop)

    def assert_degraded(self, section, **fields):
        s = self.snap()
        self.assertIn(f"{section} failed: {type(RuntimeError()).__name__}", s["warnings"])
        self.assertFalse(any("secret-value-123" in w for w in s["warnings"]))
        json.dumps(s)
        for key, value in fields.items():
            self.assertEqual(s[key], value)
        return s

    def test_state_read_failure_keeps_the_rest(self):
        self.raising("collect.load_json", RuntimeError("x"))
        s = self.snap()
        self.assertIsNone(s["state"])
        self.assertIs(s["state_ok"], False)
        json.dumps(s)

    def test_normalize_failure(self):
        self.raising("collect.normalize_items")
        s = self.assert_degraded("normalize")
        self.assertEqual(len(s["state"]["items"]), 2)

    def test_agent_listing_failure(self):
        self.raising("collect.agent_listing")
        s = self.assert_degraded("claude agents")
        self.assertIsNone(s["session"]["alive"])
        self.assertTrue(s["session"]["transcript"])

    def test_transcript_state_failure(self):
        self.raising("collect.transcript_state")
        s = self.assert_degraded("transcript state")
        self.assertIs(s["session"]["asking"], False)
        self.assertTrue(s["session"]["recent"])

    def test_recent_messages_failure(self):
        self.raising("collect.recent_messages")
        s = self.assert_degraded("recent messages")
        self.assertEqual(s["session"]["recent"], [])

    def test_session_facts_failure(self):
        self.raising("collect.find_transcript")
        s = self.assert_degraded("session facts")
        self.assertIsNone(s["session"]["transcript"])
        self.assertEqual(s["subagents"], [])

    def test_subagents_failure(self):
        self.raising("collect.active_subagents")
        self.assert_degraded("subagents", subagents=[])

    def test_worktrees_failure(self):
        self.raising("collect.worktrees")
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump({"state": os.path.join(FIX, "state.json"), "worktrees": "wt"}, f)
        s = collect.snapshot(cfg)
        self.assertIn("worktrees failed: RuntimeError", s["warnings"])
        self.assertEqual(s["worktrees"], [])
        json.dumps(s)

    def test_pr_fetch_failure(self):
        self.raising("collect.fetch_prs")
        self.assert_degraded("prs", prs=None, prs_ok=False)

    def test_contract_failure(self):
        self.raising("collect.contract")
        self.assert_degraded("contract", contract=[])

    def test_bad_json_line_and_unparseable_timestamp_in_transcript(self):
        with open(self.transcript(), "a", encoding="utf-8") as f:
            f.write("{not json\n")
            f.write(json.dumps({"type": "assistant", "timestamp": 12345, "message": {"content": [{"type": "text", "text": "ok?"}]}}) + "\n")
            f.write(json.dumps({"type": "system", "subtype": "turn_duration", "timestamp": "not-a-time"}) + "\n")
            f.write(json.dumps({"type": "user", "origin": "weird", "message": {"content": [None, 3]}}) + "\n")
        s = self.snap()
        json.dumps(s)
        self.assertEqual(len(s["state"]["items"]), 2)
        self.assertIn(s["session"]["asking"], (True, False))

    def test_subagent_meta_that_is_not_json(self):
        folder = os.path.join(self.projects, "-tmp-proj", "sess-1", "subagents")
        with open(os.path.join(folder, "a1.meta.json"), "w", encoding="utf-8") as f:
            f.write("not json at all")
        with open(os.path.join(folder, "a2.meta.json"), "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        s = self.snap()
        json.dumps(s)
        self.assertEqual(s["warnings"], [])

    def test_main_prints_json_even_when_snapshot_itself_fails(self):
        self.raising("collect.snapshot")
        out = mock.MagicMock()
        with mock.patch("sys.argv", ["collect.py", "--config", os.path.join(FIX, "config.json")]), mock.patch("sys.stdout", out):
            collect.main()
        printed = "".join(c.args[0] for c in out.write.call_args_list)
        data = json.loads(printed)
        self.assertIn("snapshot failed: RuntimeError", data["warnings"])
        self.assertIs(data["state_ok"], False)
