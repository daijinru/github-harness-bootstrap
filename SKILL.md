---
name: github-harness-bootstrap
description: Set up or extend issue-linked delivery in a GitHub repository, from scoped commits and PR checks through protected merges and on-demand releases. Use this skill when adopting the workflow in another project or integrating it with existing CI.
---

# Set up a GitHub delivery harness

**English** · [简体中文](SKILL.zh-CN.md)

Build the harness in the target repository. A maintainer should be able to follow one issue to its commits, pull request, check results, and confirmed merge or release. Honor a request to stop at local changes, a commit, or a PR.

## Inspect the target

Read the repository's contributor instructions, fetch and push URLs for `origin`, default branch, workflows, lockfiles, and build and test commands. When online, confirm the repository and default branch with `gh repo view --json nameWithOwner,defaultBranchRef`. Identify what users receive (for example, a binary, package, or container) and where they get it. Record the names, runners, and permissions of existing checks so they can be reused.

## Set up the workflow

1. From this skill's directory, preview the change with `python3 scripts/bootstrap.py /path/to/target`. The script accepts HTTPS and SSH origins on github.com. If the project already has a shell check that runs on a clean Ubuntu runner, add `--check-script scripts/ci.sh` with its actual path. If the cached remote default branch is absent or stale, pass the verified branch name with `--base`. For forks with different fetch and push targets, identify the source and destination of the PR and adapt the workflow to that layout.
2. Rerun the same command with `--apply` to create the previewed files. The target receives `.github/harness.json` and `scripts/harness.py`. Use Python 3, Git, and an authenticated GitHub CLI for delivery. If an existing file has different contents, inspect the reported path and integrate the changes. In a project with CI, check its triggers and job names and fill in missing PR coverage. For a new project, wire up its real dependency installation, build, and test commands and select the platforms they require.
3. Follow the [delivery guide](assets/delivery.md) to connect pull requests, branch protection, and releases. Add the relevant commands, branch, check names, and asset names to the target project's contributor instructions. The new harness should work independently of the skill directory. Preserve the project's review requirements, merge queue, and external CI providers.
4. Reuse an existing publisher. For a new project that ships one GitHub Release attachment, write and run a packaging script that accepts a version tag and an output path, builds the artifact, and tests it. Once you have checked for existing publishers of the same artifact, preview the release workflow by adding arguments such as `--release-script scripts/package.sh --asset tool.tar.gz --tag-pattern 'v*' --runner ubuntu-latest`. For registries, multi-platform artifacts, and deployed services, adapt the build to the target and use the delivery guide to verify what users receive.

If the preview returns `release_candidate`, the repository already has a custom workflow. Inspect the rendered YAML in that field alongside existing publishers, including reusable workflows. Extend the existing job if both would publish the same artifact. If the existing workflows only run CI, write the rendered YAML to a new release workflow and review the resulting diff.

If opening an issue should start implementation, connect a trusted task executor separately. The developer or executor implements the change before the first issue-linked commit.

## Verify the result

- Run `python3 scripts/test_bootstrap.py -v` in this skill directory for offline regression tests. On the target, preview, apply, and apply again. The second application should create zero files. Verify that existing CI and local edits are intact. Run the generated `scripts/harness.py status` from the repository root and a subdirectory using the corresponding script path. Check the repository and branch, then run the project's actual checks.
- In an isolated Git repository or the target's existing tests, exercise three failures: an extra staged path, a branch containing commits for another issue, and a PR whose checks passed but whose merge is still pending. Verify the selected release artifact as described in the delivery guide.
- When authorized to deliver online, follow a real change and read its PR URL, check results, and merge SHA from GitHub. Trigger a release only when requested. For local-only work, report which checks ran and which require GitHub access or a real artifact.
