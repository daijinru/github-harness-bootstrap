# Deliver an issue through GitHub

**English** · [简体中文](delivery.zh-CN.md)

Substitute the target repository, default branch, issue number, PR number, and actual paths for `OWNER/REPO`, `BASE`, `N`, `PR`, and the example filenames. Record the adapted commands in the target project's contributor instructions. File arguments to the harness are relative to the repository root.

## Issue and commits

Check for an existing request with `gh issue list -R OWNER/REPO --state open`. If you need a new issue, describe the expected outcome and how to verify it in `issue.md`, then run `gh issue create -R OWNER/REPO --title "..." --body-file issue.md`. Read it back with `gh issue view N -R OWNER/REPO`. Track each independently verifiable outcome in its own issue.

Branch from the latest `origin/BASE`. Implement the change, run the project's checks, and stage the files or hunks for this issue. Review `git diff --cached` and run the commands below. Keep the returned SHA. The commit command checks the issue on GitHub and compares the declared paths with the entire index. If a file is partially staged, the commit includes only its staged changes.

```sh
python3 scripts/harness.py commit N "Implement the requested outcome" -- path/to/file
python3 scripts/harness.py verify-branch N
```

## Pull requests and branch protection

1. Push the SHA and branch name returned by `verify-branch` using `git push origin SHA:refs/heads/BRANCH`. The verification command refreshes the remote-tracking default branch and checks every new non-merge commit for exactly one `Refs: #N` trailer. Before submitting a PR, confirm that the remote work branch points to the reviewed local SHA.
2. Look for an existing PR with the same base and source branch in the same repository. To create one, run `gh pr create -R OWNER/REPO --base BASE --head BRANCH --title "..." --body-file pr.md` with `Closes #N` in the description. Preserve the existing description when reusing a PR. Use `gh pr view PR -R OWNER/REPO --json baseRefName,headRefOid,isCrossRepository,closingIssuesReferences` to verify the target, SHA, source, and single issue GitHub will close.
3. Run the checks on a PR before making them mandatory. Read the observed check names and providers from GitHub. Inspect active rules with `gh api repos/OWNER/REPO/rules/branches/BASE`, and read classic branch protection settings when applicable. URL-encode branch names in API paths. Verify that the rules require a PR, preserve existing reviews, and bind each required check to the intended provider. Required checks must run on every PR eligible to merge and on merge-group commits when the project uses a queue. With read-only access, identify the specific setting a maintainer needs to change.
4. Once auto-merge and protection are active and delivery is authorized, use `gh pr merge PR -R OWNER/REPO --auto --match-head-commit SHA` with the merge, squash, or rebase strategy the repository allows. Follow the queue policy where applicable. Watch with `gh pr checks PR -R OWNER/REPO --watch`, then read the PR state. Allow time for checks to register. On failure, inspect the job, fix the same branch, and reverify. When a review is required, report the PR and pending action. Resume by PR number after an interruption.
5. Run `python3 scripts/harness.py merge-receipt PR` to obtain the merge SHA confirmed by GitHub. For an authorized delivery, post the evidence and PR link to the issue and check its closed state. After an uncertain write, read back the PR or comment before retrying.

## Releases and deployments

Use the project's version scheme, release permissions, and artifact format. For a requested release, select a verified SHA on the remote default branch and bind the tag or existing release entry point to it. To resume, inspect the tag, workflow, and assets and continue the same version. Stop if the tag identifies a different commit. Give PR builds read access and scope write permissions and deployment credentials to trusted publishing jobs.

| What users receive | Evidence to collect |
| --- | --- |
| GitHub Release attachment | Build from the tagged commit, test the artifact and its embedded version, then publish. Run `python3 scripts/harness.py release-receipt TAG EXACT_ASSET_NAME` to download the asset with authenticated gh and verify its size and GitHub SHA-256 digest. If public access is part of delivery, also download anonymously from the public URL and compare the digest. |
| Package or container image | Fetch the published version from the intended registry, verify its digest, and install or start that exact version. |
| Deployed service | Read the commit or image digest running in the target environment, match it to the release, and run the service's health check. |

Report the evidence actually observed. Include the version, source commit, workflow URL, and artifact location for a release. For a deployment, also include the environment and its health-check result.
