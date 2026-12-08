# GitHub Harness Bootstrap

**English** · [简体中文](README.zh-CN.md)

Use a GitHub issue to track a change from the first commit through a protected pull request. This skill helps a coding agent set up that workflow in an existing repository. It includes a standalone Python harness, PR checks, and an optional tag-triggered workflow for publishing one GitHub Release asset.

![Architecture of GitHub Harness Bootstrap. Setup writes a helper and config into the target repository. Each issue goes through local implementation and a checked PR. Pushing a version tag starts the release workflow.](docs/architecture.svg)

## Try it on a repository

You need Python 3.8+, Git 2.28+, and a target checkout with a github.com `origin`. To read issues, pull requests, or release receipts, sign in with the GitHub CLI (`gh`). From the skill directory, preview the files that would be created:

```sh
python3 scripts/bootstrap.py /path/to/project
```

Review the repository name and default branch. Add `--apply` to the same command to create the files. If the target already has CI, the preview lists its workflows so you can integrate the required checks. See the [skill instructions](SKILL.md) for setup parameters and the [delivery guide](assets/delivery.md) for the issue-to-release workflow.

## How this repository ships

This repository uses its own harness. Run `bash scripts/ci.sh` to verify the generated configuration, build the skill ZIP, and run the regression suite from the extracted archive. Each change goes through an issue, a branch, and a PR. The required check on `main` is `harness-verify`. Maintainers push a version tag when a release is requested. See the [contributor instructions](AGENTS.md).
