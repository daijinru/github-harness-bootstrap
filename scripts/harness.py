"""Issue-linked Git delivery for the repository named in .github/harness.json."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote


def run(*args, data=None):
    return subprocess.run(args, input=data, text=True, stdout=subprocess.PIPE,
                          check=True).stdout


def git(*args):
    return run("git", *args).rstrip("\n")


def origin_repo():
    names = set()
    for mode in ([], ["--push"]):
        urls = git("remote", "get-url", *mode, "--all", "origin").splitlines()
        for url in urls:
            match = re.fullmatch(
                r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?", url)
            if not match:
                raise ValueError("Expected a github.com origin. Check its fetch and push URLs.")
            names.add(match[1].lower())
    if len(names) != 1:
        raise ValueError("The origin fetch and push URLs must identify the same repository.")
    return names.pop()


def gh_api(repo, suffix):
    return json.loads(run("gh", "api", "--hostname", "github.com", f"repos/{repo}/{suffix}"))


def check_issue(repo, number):
    if not re.fullmatch(r"[1-9][0-9]*", number):
        raise ValueError("Expected a positive issue number.")
    issue = gh_api(repo, f"issues/{number}")
    if "pull_request" in issue or issue["html_url"].lower() != f"https://github.com/{repo}/issues/{number}":
        raise ValueError("Expected an issue belonging to the configured repository.")


def work_branch(base):
    branch = git("branch", "--show-current")
    if not branch or branch == base:
        raise ValueError("Switch to an issue branch first.")
    return branch


def commit(repo, base, args):
    work_branch(base)
    if not args.subject.strip() or len(args.subject.splitlines()) != 1:
        raise ValueError("Supply a one-line commit subject.")
    for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer"):
        if Path(git("rev-parse", "--git-path", state)).exists():
            raise ValueError("Finish the in-progress Git operation first.")
    staged = run("git", "diff", "--cached", "--no-renames", "--name-only", "-z")
    paths = {os.path.normpath(path) for path in args.paths}
    if set(staged.split("\x00")[:-1]) != paths:
        raise ValueError("Declared paths differ from the index. Inspect git diff --cached.")
    check_issue(repo, args.issue)
    git("diff", "--cached", "--check")
    git("commit", "-m", args.subject, "-m", f"Refs: #{args.issue}")
    return {"issue": args.issue, "sha": git("rev-parse", "HEAD")}


def verify_branch(repo, base, number):
    branch = work_branch(base)
    check_issue(repo, number)
    tracking = f"refs/remotes/origin/{base}"
    git("fetch", "--no-tags", "origin", f"refs/heads/{base}:{tracking}")
    head = git("rev-parse", "HEAD")
    commits = git("rev-list", "--no-merges", f"{tracking}..{head}").splitlines()
    if not commits:
        raise ValueError("The branch has no issue commits.")
    for sha in commits:
        trailers = run("git", "interpret-trailers", "--parse", data=run("git", "show", "-s", "--format=%B", sha))
        refs = [line for line in trailers.splitlines() if line.lower().startswith("refs:")]
        if refs != [f"Refs: #{number}"]:
            raise ValueError(f"{sha} must carry exactly one Refs: #{number} trailer.")
    return {"branch": branch, "sha": head, "issue": number, "commits": len(commits)}


def merge_receipt(repo, base, number):
    pr = gh_api(repo, f"pulls/{number}")
    if (not pr["merged"] or not pr["merge_commit_sha"] or pr["base"]["ref"] != base
            or pr["base"]["repo"]["full_name"].lower() != repo):
        raise ValueError("GitHub has not confirmed a merge into the configured base.")
    return {"outcome": "merged", "url": pr["html_url"], "sha": pr["merge_commit_sha"]}


def release_receipt(repo, tag, asset):
    release = gh_api(repo, f"releases/tags/{quote(tag, safe='')}")
    if release["draft"] or release["tag_name"] != tag:
        raise ValueError("Expected a published release for this tag.")
    files = [f for f in release["assets"] if f["name"] == asset and f["state"] == "uploaded"]
    if len(files) != 1 or not re.fullmatch(r"sha256:[0-9a-f]{64}", files[0].get("digest") or ""):
        raise ValueError("Expected an uploaded asset with a GitHub SHA-256 digest.")
    item = files[0]
    with tempfile.TemporaryFile() as download:
        subprocess.run(["gh", "api", "--hostname", "github.com", "-H", "Accept: application/octet-stream",
                        f"repos/{repo}/releases/assets/{item['id']}"], stdout=download, check=True)
        size = download.tell()
        download.seek(0)
        digest = hashlib.sha256()
        for chunk in iter(lambda: download.read(1024 * 1024), b""):
            digest.update(chunk)
    if not size or size != item["size"] or f"sha256:{digest.hexdigest()}" != item["digest"]:
        raise ValueError("Downloaded asset size or digest differs from the release metadata.")
    return {"outcome": "verified", "tag": tag, "asset": asset, "bytes": size,
            "sha256": digest.hexdigest(), "url": item["browser_download_url"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="op", required=True)
    commands.add_parser("status")
    create = commands.add_parser("commit", help="commit only the reviewed index")
    create.add_argument("issue")
    create.add_argument("subject")
    create.add_argument("paths", nargs="+")
    commands.add_parser("verify-branch").add_argument("issue")
    commands.add_parser("merge-receipt").add_argument("pr", type=int)
    release = commands.add_parser("release-receipt")
    release.add_argument("tag")
    release.add_argument("asset")
    args = parser.parse_args()
    os.chdir(git("rev-parse", "--show-toplevel"))
    config = json.loads(Path(".github/harness.json").read_text())
    repo, base = config["repository"], config["default_branch"]
    if origin_repo() != repo:
        raise ValueError("This origin differs from .github/harness.json.")
    if args.op == "commit":
        result = commit(repo, base, args)
    elif args.op == "verify-branch":
        result = verify_branch(repo, base, args.issue)
    elif args.op == "merge-receipt":
        result = merge_receipt(repo, base, args.pr)
    elif args.op == "release-receipt":
        result = release_receipt(repo, args.tag, args.asset)
    else:
        result = {"repository": repo, "default_branch": base, "branch": git("branch", "--show-current"),
                  "changes": git("status", "--short").splitlines()}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as error:
        sys.exit(str(error))
