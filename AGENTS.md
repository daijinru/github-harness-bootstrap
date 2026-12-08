# Working on GitHub Harness Bootstrap

Run `python3 scripts/harness.py status` first. Use the [delivery guide](assets/delivery.md) for issue, PR, merge and release commands. The repository is `daijinru/github-harness-bootstrap` and the default branch is `main`.

1. Reuse or create a GitHub issue for each independently verifiable result. Read the acceptance criteria and branch from the latest `origin/main`.
2. Run `bash scripts/ci.sh`. Review the diff and stage the named paths. Use `python3 scripts/harness.py commit N "Subject" -- paths...`, then `python3 scripts/harness.py verify-branch N`. If the portable helper changes, keep `assets/harness.py` and its generated copy in `scripts/` identical.
3. Push the verified SHA to the issue branch. Create or reuse a PR into `main`, verify its head and closing issue, and use GitHub auto-merge under the required Actions check `harness-verify`. Honor the requested stopping point.
4. Read `python3 scripts/harness.py merge-receipt PR`, post the evidence on the issue, and fast-forward local `main` to the confirmed merge.
5. When asked to release, tag the verified default-branch commit with a fresh `v*` version. The tag workflow builds and tests `github-harness-bootstrap.zip`. Verify the uploaded file with `python3 scripts/harness.py release-receipt TAG github-harness-bootstrap.zip`.
