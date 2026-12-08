"""Preview or install a GitHub delivery harness in the target Git checkout."""

import argparse
import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets"
helpers = runpy.run_path(str(ASSETS / "harness.py"))
git = helpers["git"]
WORKFLOW = Path(".github/workflows/harness-checks.yml")
RELEASE = Path(".github/workflows/harness-release.yml")


def checks_workflow(base, script):
    escaped = re.sub(r"([!+])", r"\\\1", base)
    return f"""name: Harness checks
on:
  pull_request:
    branches: [{json.dumps(escaped, ensure_ascii=False)}]
  merge_group:
permissions:
  contents: read
jobs:
  verify:
    name: harness-verify
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: bash ./{script}
"""


def local_script(root, name):
    script = Path(name)
    if (script.is_absolute() or ".." in script.parts or not script.is_file()
            or root not in script.resolve().parents or not re.fullmatch(r"[a-zA-Z0-9._/-]+", str(script))):
        raise ValueError("Supply a repository-relative shell script with a shell-safe path.")
    return str(script)


def bootstrap(args):
    os.chdir(args.target)
    root = Path(git("rev-parse", "--show-toplevel")).resolve()
    os.chdir(root)
    repo = helpers["origin_repo"]()
    base = args.base
    if not base:
        ref = subprocess.run(["git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"],
                             capture_output=True, text=True).stdout.strip()
        if not ref.startswith("origin/"):
            raise ValueError("No cached origin/HEAD. Read the GitHub default branch and pass --base NAME.")
        base = ref[len("origin/"):]
    git("check-ref-format", "--branch", base)
    config = {"repository": repo, "default_branch": base}
    files = {
        Path(".github/harness.json"): json.dumps(config, indent=2) + "\n",
        Path("scripts/harness.py"): (ASSETS / "harness.py").read_text(),
    }
    workflows = sorted(p for p in Path(".github/workflows").glob("*")
                       if p.suffix in (".yaml", ".yml"))
    release_candidate = {}
    if args.check_script:
        script = local_script(root, args.check_script)
        if not workflows or WORKFLOW in workflows or workflows == [RELEASE]:
            if "$" + "{{" in base:
                raise ValueError("Adapt the branch filter manually for this branch name.")
            files[WORKFLOW] = checks_workflow(base, script)
    if any((args.release_script, args.asset, args.tag_pattern, args.runner)):
        if not all((args.release_script, args.asset, args.tag_pattern, args.runner)):
            raise ValueError("Supply --release-script, --asset, --tag-pattern and --runner together.")
        script = local_script(root, args.release_script)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.asset):
            raise ValueError("Use a single asset filename, e.g. widgets.tar.gz.")
        if not re.fullmatch(r"[A-Za-z0-9._/*?-]+", args.tag_pattern):
            raise ValueError("Use a simple tag pattern such as v*.")
        if not re.fullmatch(r"(ubuntu|macos)-[A-Za-z0-9.-]+", args.runner):
            raise ValueError("Choose an Ubuntu or macOS GitHub-hosted runner for the bash packaging script.")
        template = (ASSETS / "release.yml.template").read_text()
        substitutions = {"TAG_PATTERN": json.dumps(args.tag_pattern), "RUNNER": json.dumps(args.runner),
                         "ASSET": json.dumps(args.asset), "SCRIPT": script}
        rendered = re.sub(
            r"__(TAG_PATTERN|RUNNER|ASSET|SCRIPT)__", lambda match: substitutions[match[1]], template)
        if set(workflows) - {WORKFLOW, RELEASE} and RELEASE not in workflows:
            # Existing workflows can call reusable publishers or trigger on all pushes.
            release_candidate = {"release_candidate": rendered}
        else:
            files[RELEASE] = rendered
    pending = []
    for path, content in files.items():
        if any(p.is_symlink() for p in (path, *path.parents)):
            raise ValueError(f"Inspect the symlink at {path} or its parent before installing.")
        if path.exists():
            if not path.is_file() or path.read_text() != content:
                raise ValueError(f"Existing file differs: {path}. Integrate it manually.")
        else:
            pending.append(path)
    if args.apply:
        for path in pending:
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("x") as output:
                output.write(files[path])
    return {**config, **release_candidate, "mode": "apply" if args.apply else "preview",
            "created" if args.apply else "would_create": list(map(str, pending)),
            "existing_workflows": list(map(str, workflows)),
            "ci": "harness-verify" if WORKFLOW in files else
                  "inspect existing workflows" if workflows else "add a project-specific PR check"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="path inside the target Git checkout")
    parser.add_argument("--base", help="confirmed default branch when origin/HEAD is missing or stale")
    parser.add_argument("--check-script", help="project shell script runnable on a clean Ubuntu runner")
    parser.add_argument("--release-script", help="project shell script taking TAG and OUTPUT_PATH")
    parser.add_argument("--asset", help="exact release asset filename")
    parser.add_argument("--tag-pattern", help="project release tag glob")
    parser.add_argument("--runner", help="GitHub-hosted build runner label")
    parser.add_argument("--apply", action="store_true", help="create the previewed files locally")
    try:
        print(json.dumps(bootstrap(parser.parse_args()), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
