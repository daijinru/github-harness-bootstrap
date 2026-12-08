"""Run with python3. Uses disposable Git repositories and an offline gh substitute."""

import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

INSTALL = Path(__file__).with_name("bootstrap.py").resolve()
REAL_GIT = shutil.which("git")
PACKAGE = ["--release-script", "scripts/package.sh", "--asset", "tool.zip",
           "--tag-pattern", "release-*", "--runner", "macos-15"]


class LanguageNavigationTests(unittest.TestCase):
    def test_skill_and_delivery_guides_are_reachable_in_both_languages(self):
        root = INSTALL.parents[1]
        documents = {
            "SKILL.md": {"SKILL.zh-CN.md", "assets/delivery.md"},
            "SKILL.zh-CN.md": {"SKILL.md", "assets/delivery.zh-CN.md"},
            "assets/delivery.md": {"delivery.zh-CN.md"},
            "assets/delivery.zh-CN.md": {"delivery.md"},
        }
        for name, required in documents.items():
            with self.subTest(document=name):
                page = root / name
                links = set(re.findall(r"\[[^\]]+\]\(([^)]+)\)", page.read_text()))
                self.assertFalse(required - links, required - links)
                for target in required:
                    self.assertTrue((page.parent / target).is_file(), target)


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.cli = self.repo / "scripts/harness.py"
        self.env = {**os.environ, "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "Fixture", "GIT_COMMITTER_NAME": "Fixture",
                    "GIT_AUTHOR_EMAIL": "fixture@example.invalid", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
                    "REAL_GIT": REAL_GIT, "LOCAL_ORIGIN": str(self.root / "origin.git"),
                    "FIXTURE_JSON": str(self.root / "reply"), "PAYLOAD": str(self.root / "payload")}
        self.shim("git", """#!/bin/sh
if [ "$1" = fetch ] && [ "$3" = origin ]; then
    exec "$REAL_GIT" fetch --no-tags "$LOCAL_ORIGIN" "$4"
fi
exec "$REAL_GIT" "$@"
""")
        self.shim("gh", """#!/bin/sh
case "$*" in
  *repos/example/widget/releases/assets/37) cat "$PAYLOAD";;
  *repos/example/widget/*) cat "$FIXTURE_JSON";;
  *) exit 2;;
esac
""")
        self.git("init", "-q", "-b", "稳定版")
        self.git("remote", "add", "origin", "git@github.com:example/widget.git")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/稳定版")
        self.write("scripts/ci.sh", "exit 0\n")
        self.write("scripts/package.sh", 'printf "%s" "$1" > "$2"\n')
        self.git("add", "scripts")
        self.git("commit", "-qm", "Fixture base")
        self.call(REAL_GIT, "clone", "-q", "--bare", self.repo, self.root / "origin.git")

    def shim(self, name, content):
        dest = self.bin / name
        dest.write_text(content)
        dest.chmod(0o755)

    def write(self, path, content):
        dest = self.repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content)
        return dest

    def reply(self, obj):
        (self.root / "reply").write_text(json.dumps(obj))

    def call(self, *args, ok=True, cwd=None):
        p = subprocess.run(list(map(str, args)), cwd=cwd or self.repo, env=self.env,
                           capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
        else:
            self.assertNotEqual(p.returncode, 0, p.stdout)
        return p.stdout if ok else p.stderr

    def git(self, *args):
        return self.call("git", *args).strip()

    def install(self, *args, **kw):
        return self.call(sys.executable, INSTALL, self.repo, *args, **kw)

    def harness(self, *args, **kw):
        return self.call(sys.executable, self.cli, *args, **kw)

    def test_fresh_install_preview_rerun_and_project_checks(self):
        args = ["--check-script", "scripts/ci.sh", *PACKAGE]
        preview = json.loads(self.install(*args))
        self.assertEqual(preview["default_branch"], "稳定版")
        self.assertEqual(len(preview["would_create"]), 4)
        self.assertFalse(self.cli.exists())
        self.assertEqual(json.loads(self.install(*args, "--apply"))["created"], preview["would_create"])
        self.assertEqual(json.loads(self.install(*args, "--apply"))["created"], [])
        checks = (self.repo / ".github/workflows/harness-checks.yml").read_text()
        self.assertIn('branches: ["稳定版"]', checks)
        self.call("bash", "scripts/ci.sh")
        self.call("bash", "scripts/package.sh", "release-1", self.root / "tool.zip")
        self.assertEqual((self.root / "tool.zip").read_text(), "release-1")
        self.assertEqual(json.loads(self.harness("status", cwd=self.repo / "scripts"))["repository"], "example/widget")

    def test_existing_ci_and_collision(self):
        old = self.write(".github/workflows/company.yaml", "name: Team checks\n")
        self.install("--check-script", "scripts/ci.sh", "--apply")
        self.assertEqual(list(old.parent.iterdir()), [old])
        self.assertEqual(old.read_text(), "name: Team checks\n")
        self.cli.write_text("custom entry point\n")
        self.assertIn("Existing file differs", self.install("--apply", *PACKAGE, ok=False))
        self.assertFalse((old.parent / "harness-release.yml").exists())

    def test_release_candidate_with_existing_publish_workflow(self):
        current = self.write(".github/workflows/publish.yml", "on: {push: {tags: ['release-*']}}\n")
        receipt = json.loads(self.install("--apply", *PACKAGE))
        self.assertIn('tags: ["release-*"]', receipt["release_candidate"])
        self.assertEqual(list(current.parent.iterdir()), [current])
        self.assertEqual(json.loads(self.install("--apply", *PACKAGE))["created"], [])

    def test_commit_index_partial_file_and_mixed_history(self):
        self.install("--apply")
        self.git("switch", "-qc", "feature")
        self.reply({"html_url": "https://github.com/example/widget/issues/7"})
        path = self.write("sample.txt", "reviewed\n")
        self.git("add", "sample.txt")
        path.write_text("later edit\n")
        self.write("unrelated", "other")
        self.git("add", "unrelated")
        before = self.git("rev-parse", "HEAD")
        self.assertIn("index", self.harness("commit", "7", "Work", "--", "./sample.txt", ok=False))
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.git("restore", "--staged", "unrelated")
        self.reply({"pull_request": {}, "html_url": "https://github.com/example/widget/pull/7"})
        self.assertIn("Expected an issue", self.harness("commit", "7", "Work", "--", "sample.txt", ok=False))
        self.reply({"html_url": "https://github.com/example/widget/issues/7"})
        receipt = json.loads(self.harness("commit", "7", "Work", "--", "./sample.txt"))
        self.assertEqual(self.git("show", "HEAD:sample.txt"), "reviewed")
        self.assertEqual(path.read_text(), "later edit\n")
        self.assertEqual(json.loads(self.harness("verify-branch", "7"))["sha"], receipt["sha"])
        self.git("commit", "--allow-empty", "-qm", "Another task", "-m", "Refs: #8")
        self.assertIn("Refs: #7", self.harness("verify-branch", "7", ok=False))

    def test_target_and_merge_receipt(self):
        self.install("--apply")
        pr = {"merged": False, "merge_commit_sha": "candidate", "base": {"ref": "稳定版",
              "repo": {"full_name": "example/widget"}}, "html_url": "https://github.com/example/widget/pull/4"}
        self.reply(pr)
        self.assertIn("not confirmed", self.harness("merge-receipt", "4", ok=False))
        pr.update(merged=True, merge_commit_sha="confirmed")
        self.reply(pr)
        self.assertEqual(json.loads(self.harness("merge-receipt", "4"))["sha"], "confirmed")
        self.git("remote", "set-url", "--push", "origin", "git@github.com:elsewhere/widget.git")
        self.assertIn("same repository", self.harness("status", ok=False))

    def test_downloaded_release_bytes(self):
        self.install("--apply")
        digest = hashlib.sha256(b"good").hexdigest()
        asset = {"id": 37, "name": "tool.zip", "size": 4, "state": "uploaded",
                 "digest": "sha256:" + digest, "browser_download_url": "https://example.invalid/tool.zip"}
        release = {"tag_name": "release-1", "draft": False, "assets": [asset]}
        self.reply(release)
        payload = self.root / "payload"
        payload.write_bytes(b"good")
        self.assertEqual(json.loads(self.harness("release-receipt", "release-1", "tool.zip"))["sha256"], digest)
        payload.write_bytes(b"evil")
        self.assertIn("digest differs", self.harness("release-receipt", "release-1", "tool.zip", ok=False))
        release["draft"] = True
        self.reply(release)
        self.assertIn("published release", self.harness("release-receipt", "release-1", "tool.zip", ok=False))


if __name__ == "__main__":
    unittest.main()
