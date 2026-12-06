const dir = process.argv[2];
const { unsafeVars, fill } = await import(`${dir}/actions/placeholders.js`);

let pass = 0, fail = 0;
const expect = (label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

const merge = ["gh", "pr", "merge", "{pr}", "--repo", "{pr_repo}", "--squash"];
const tell = "Batch {id} PR #{pr} was merged.";
const vars = (pr, id) => ({ pr, id, pr_repo: "example/deploy" });

expect("plain values are safe", unsafeVars([...merge, tell], vars("41", "3")), null);
expect("pr --admin is refused", unsafeVars([...merge, tell], vars("--admin", "3")), '{pr} is "--admin", not a plain value');
expect("pr with spaces is refused", unsafeVars(merge, vars("41 --admin", "3")), '{pr} is "41 --admin", not a plain value');
expect("missing pr is refused", unsafeVars(merge, vars("", "3")), '{pr} is "", not a plain value');
expect("id with a flag is refused", unsafeVars(["echo", "{id}"], vars("41", "-rf")), '{id} is "-rf", not a plain value');
expect("id with a slash is refused", unsafeVars(["echo", "{id}"], vars("41", "a/b")), '{id} is "a/b", not a plain value');
expect("id in the session text is checked", unsafeVars(["true", "Batch {id} done"], vars("", "x y")), '{id} is "x y", not a plain value');
expect("ids with dots and dashes are fine", unsafeVars(["echo", "{id}"], vars("", "rc-3.1_b")), null);
expect("unused placeholders are not checked", unsafeVars(["true"], vars("--admin", "-rf")), null);
expect("pr_repo comes from the config and is not checked", unsafeVars(["echo", "{pr_repo}"], { pr_repo: "-x" }), null);
expect("fill replaces every placeholder", fill("{pr}/{pr_repo}/{id}/{id}", vars("41", "3")), "41/example/deploy/3/3");

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
