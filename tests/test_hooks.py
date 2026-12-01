"""Offline hook regressions: temporary repos, stub tools, and captured notifications.

Run: python3 -B -m unittest discover -s tests -p test_hooks.py -v
Requires bash, git, jq and standard Unix utilities; no formatter/package installs.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HOOKS = Path(__file__).resolve().parents[1] / "hooks"


class HookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [name for name in ("bash", "git", "jq") if not shutil.which(name)]
        if missing:
            raise RuntimeError("Hook tests require: " + ", ".join(missing))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="forge-hook-tests-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "repo"
        self.root.mkdir()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.scratch = self.base / "scratch"
        self.scratch.mkdir()
        self.tool_log = self.base / "tools.jsonl"
        self.curl_log = self.base / "curl.json"
        self.env = os.environ.copy()
        for key in list(self.env):
            if key.startswith(("GIT_", "FORGE_TEST_")):
                self.env.pop(key)
        self.env.update(
            PATH=str(self.bin) + os.pathsep + self.env.get("PATH", ""),
            CLAUDE_PROJECT_DIR=str(self.root),
            TMPDIR=str(self.scratch),
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            FORGE_NTFY_TOPIC="fixture-no-network",
            FORGE_TEST_TOOL_LOG=str(self.tool_log),
            FORGE_TEST_CURL_LOG=str(self.curl_log),
            FORGE_TEST_FIRST_RC="0",
            FORGE_TEST_LAST_RC="0",
            FORGE_TEST_ERROR='fixture "quoted" error\nsecond line',
        )
        stub = "#!" + sys.executable + "\n" + '''
import json, os, sys
from pathlib import Path
name = Path(sys.argv[0]).name
if name == "curl":
    Path(os.environ["FORGE_TEST_CURL_LOG"]).write_text(json.dumps(sys.argv[1:]))
    sys.exit(int(os.environ.get("FORGE_TEST_CURL_RC", "0")))
with Path(os.environ["FORGE_TEST_TOOL_LOG"]).open("a") as log:
    log.write(json.dumps([name, *sys.argv[1:]]) + "\\n")
first = name in ("gofmt", "kustomize") or "check" in sys.argv or "prettier" in sys.argv
rc = int(os.environ["FORGE_TEST_FIRST_RC" if first else "FORGE_TEST_LAST_RC"])
if rc:
    print(os.environ["FORGE_TEST_ERROR"], file=sys.stderr)
else:
    print(os.environ.get("FORGE_TEST_SUCCESS", "formatted"))
sys.exit(rc)
'''
        for name in ("npx", "uv", "gofmt", "golangci-lint", "kustomize", "curl"):
            script = self.bin / name
            script.write_text(stub)
            script.chmod(0o755)

    def hook(self, name, payload=None, raw=None):
        return subprocess.run(
            ["bash", str(HOOKS / name)],
            input=json.dumps(payload or {}) if raw is None else raw,
            cwd=self.root, env=self.env, text=True, capture_output=True, timeout=20,
        )

    def quality(self, suffix="py", legacy=False):
        source = self.root / ("sample." + suffix)
        source.touch()
        payload = {"args": {"filePath": str(source)}} if legacy else {
            "tool_input": {"file_path": str(source)}
        }
        return self.hook("post-edit-quality.sh", payload)

    def context(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        try:
            output = json.loads(result.stdout)
        except json.JSONDecodeError:
            self.fail("First quality failure must emit legal JSON context: " + repr(result.stdout))
        specific = output["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "PostToolUse")
        self.assertIn(self.env["FORGE_TEST_ERROR"], specific["additionalContext"])
        return specific["additionalContext"]

    def test_first_quality_command_failure_survives_later_success(self):
        self.env["FORGE_TEST_FIRST_RC"] = "7"
        for suffix in ("py", "ts", "go"):
            with self.subTest(suffix=suffix):
                self.context(self.quality(suffix))
        self.assertEqual(len(self.tool_log.read_text().splitlines()), 6)

    def test_last_quality_command_failure_is_feedback(self):
        self.env["FORGE_TEST_LAST_RC"] = "9"
        for suffix in ("py", "tsx", "go"):
            with self.subTest(suffix=suffix):
                self.context(self.quality(suffix))

    def test_second_identical_failure_uses_stderr_and_exit_2(self):
        self.env["FORGE_TEST_LAST_RC"] = "1"
        self.context(self.quality())
        result = self.quality()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn(self.env["FORGE_TEST_ERROR"], result.stderr)
        self.assertIn("2nd", result.stderr)

    def test_success_resets_same_file_strike(self):
        self.env["FORGE_TEST_LAST_RC"] = "1"
        self.quality()
        self.env["FORGE_TEST_LAST_RC"] = "0"
        success = self.quality()
        self.assertEqual((success.returncode, success.stdout, success.stderr), (0, "", ""))
        self.assertEqual(list((self.root / ".forge/state").glob(".quality-strikes.*")), [])
        self.env["FORGE_TEST_LAST_RC"] = "1"
        self.context(self.quality())

    def test_changed_error_replaces_prior_strike(self):
        self.env["FORGE_TEST_LAST_RC"] = "1"
        self.quality()
        self.env["FORGE_TEST_ERROR"] = "different failure"
        self.context(self.quality())
        self.env["FORGE_TEST_ERROR"] = 'fixture "quoted" error\nsecond line'
        self.context(self.quality())
        self.assertEqual(self.quality().returncode, 2)

    def test_successful_tool_output_does_not_change_error_fingerprint(self):
        self.env["FORGE_TEST_LAST_RC"] = "1"
        self.quality()
        self.env["FORGE_TEST_SUCCESS"] = "different timing from successful formatter"
        self.assertEqual(self.quality().returncode, 2)

    def test_different_failed_command_is_a_new_error(self):
        self.env["FORGE_TEST_FIRST_RC"] = "1"
        self.quality()
        self.env.update(FORGE_TEST_FIRST_RC="0", FORGE_TEST_LAST_RC="1")
        self.context(self.quality())

    def test_quality_success_and_legacy_input(self):
        for suffix in ("py", "js", "go"):
            result = self.quality(suffix, legacy=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_quality_unsupported_invalid_missing_and_external_inputs_fail_safe(self):
        self.assertEqual(self.quality("txt").returncode, 0)
        self.assertFalse(self.tool_log.exists())
        external = self.base / "external.py"
        external.touch()
        for raw in ("", "{", json.dumps({"tool_input": {"file_path": str(external)}}),
                    json.dumps({"tool_input": {"file_path": str(self.root / "absent.py")}})):
            result = self.hook("post-edit-quality.sh", raw=raw)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertFalse(self.tool_log.exists())

    def test_kustomize_failure_preserves_diagnostic(self):
        source = self.root / "infra/app.yaml"
        source.parent.mkdir()
        source.touch()
        self.env["FORGE_TEST_FIRST_RC"] = "1"
        self.context(self.hook("post-edit-quality.sh", {"tool_input": {"file_path": str(source)}}))

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env,
                              check=True, text=True, capture_output=True, timeout=20).stdout

    def stop_repo(self, command=None):
        self.git("init", "-q")
        self.git("config", "user.name", "Hook Test")
        self.git("config", "user.email", "hooks@example.invalid")
        (self.root / "tracked.py").write_text("clean\n")
        self.git("add", "tracked.py")
        self.git("-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        state = self.root / ".forge/state"
        state.mkdir(parents=True)
        (state / "HANDOFF.json").write_text(json.dumps({"change": "fixture"}))
        self.list = self.root / ".forge/changes/fixture/plan/verified.list"
        self.list.parent.mkdir(parents=True)
        command = command or "test ! -e newly_added.py && test \"$(cat tracked.py)\" = clean"
        self.list.write_text("# task checks\n" + command + "\n" + command + "\n")

    def test_stop_clean_run_deduplicates_then_caches(self):
        self.stop_repo()
        first = self.hook("test-gate.sh")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stderr.count("VERIFY:"), 1)
        cached = self.hook("test-gate.sh")
        self.assertEqual(cached.returncode, 0)
        self.assertNotIn("VERIFY:", cached.stderr)

    def test_stop_untracked_source_invalidates_clean_cache(self):
        self.stop_repo()
        self.assertEqual(self.hook("test-gate.sh").returncode, 0)
        (self.root / "newly_added.py").touch()
        result = self.hook("test-gate.sh")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("RED:", result.stderr)

    def test_stop_tracked_change_invalidates_clean_cache(self):
        self.stop_repo()
        self.hook("test-gate.sh")
        (self.root / "tracked.py").write_text("bad\n")
        result = self.hook("test-gate.sh")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("RED:", result.stderr)

    def test_stop_bookkeeping_only_keeps_cache(self):
        self.stop_repo()
        self.hook("test-gate.sh")
        (self.root / ".forge/state/notes.txt").write_text("bookkeeping")
        (self.root / ".worklog").mkdir()
        (self.root / ".worklog/notes.md").write_text("bookkeeping")
        result = self.hook("test-gate.sh")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("VERIFY:", result.stderr)

    def test_stop_missing_handoff_or_list_is_not_verified(self):
        result = self.hook("test-gate.sh")
        self.assertEqual(result.returncode, 0)
        self.assertIn("NOT VERIFIED:", result.stderr)
        self.stop_repo()
        self.list.unlink()
        result = self.hook("test-gate.sh")
        self.assertEqual(result.returncode, 0)
        self.assertIn("NOT VERIFIED:", result.stderr)
        self.assertFalse((self.root / ".forge/state/.last-verified-head").exists())

    def test_stop_empty_or_comment_only_list_is_not_a_pass(self):
        self.stop_repo()
        for contents in ("", "  \n# notes\n  # more notes\n"):
            with self.subTest(contents=contents):
                self.list.write_text(contents)
                result = self.hook("test-gate.sh")
                self.assertEqual(result.returncode, 0)
                self.assertIn("NOT VERIFIED:", result.stderr)
                self.assertFalse((self.root / ".forge/state/.last-verified-head").exists())

    def test_stop_recursion_guard_does_not_execute_failing_list(self):
        self.stop_repo("false")
        result = self.hook("test-gate.sh", {"stop_hook_active": True})
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("VERIFY:", result.stderr)
        self.assertFalse((self.root / ".forge/state/.last-verified-head").exists())

    def test_stop_success_sweeps_quality_markers(self):
        self.stop_repo()
        marker = self.root / ".forge/state/.quality-strikes.fixture"
        marker.touch()
        self.assertEqual(self.hook("test-gate.sh").returncode, 0)
        self.assertFalse(marker.exists())

    def test_native_notification_payload_takes_precedence(self):
        result = self.hook("notify.sh", {"notification_type": "permission_prompt",
            "message": "Permission required", "event": "old", "detail": "old message"})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "\a")
        args = json.loads(self.curl_log.read_text())
        self.assertEqual(args[args.index("-d") + 1], "[permission_prompt] Permission required")

    def test_legacy_notification_payload(self):
        result = self.hook("notify.sh", {"event": "blocked", "detail": "legacy fixture"})
        self.assertEqual(result.returncode, 0)
        self.assertIn("[blocked] legacy fixture", json.loads(self.curl_log.read_text()))

    def test_notification_invalid_payload_and_transport_failure_fail_safe(self):
        self.env["FORGE_TEST_CURL_RC"] = "22"
        result = self.hook("notify.sh", raw="{")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "\a", ""))
        self.assertIn("[info] ", json.loads(self.curl_log.read_text()))

    def test_notification_without_topic_only_rings_bell(self):
        self.env.pop("FORGE_NTFY_TOPIC")
        result = self.hook("notify.sh", {"notification_type": "idle_prompt", "message": "Idle"})
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "\a", ""))
        self.assertFalse(self.curl_log.exists())


if __name__ == "__main__":
    unittest.main()
