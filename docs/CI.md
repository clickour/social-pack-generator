# CI Troubleshooting

This project uses a local-only GitHub Actions workflow named `CI`. Its required check-run name is:

```text
Local quality gates
```

The workflow intentionally runs validation, static checks, and tests only. It does not deploy, publish, add secrets, call social-platform APIs, or install browser runtimes.

## What CI runs

The workflow in `.github/workflows/ci.yml` runs the same gate expected before commit:

```bash
python -m pip install -e .[dev,validate]
social-pack validate-registries --json
python social_pack/cli.py validate examples/campaign.example.json
python social_pack/cli.py validate-adapters contracts/platform-adapters.json
python social_pack/cli.py validate-registries --json
python social_pack/cli.py list-templates --json
python social_pack/cli.py list-platforms --json
python social_pack/cli.py list-presets --json
python scripts/validate_templates.py
python -m py_compile social_pack/cli.py scripts/validate_templates.py scripts/apply_branch_protection.py
python -m pytest tests/ -q
git diff --check
```

## Check remote runs

With GitHub CLI:

```bash
gh run list --workflow CI --limit 5
gh run view <run-id> --log-failed
gh run view <run-id> --json status,conclusion,url,headSha
```

For PRs:

```bash
gh pr checks --watch
```

The branch protection policy must use the exact check name `Local quality gates`.

## Fix a failed CI run

1. Read the failed job log with `gh run view <run-id> --log-failed`.
2. Reproduce locally with the specific failing command.
3. Add or update tests first when behavior changes.
4. Run the targeted test, then the full gate.
5. Commit and push only after local checks pass.

## Branch protection helper

The helper is dry-run by default and prints the exact API request body without network calls:

```bash
python scripts/apply_branch_protection.py --repo clickour/social-pack-generator
```

To apply remote protection later, provide a repo-scoped token and opt in explicitly:

```bash
GITHUB_TOKEN=<repo-admin-token> \
python scripts/apply_branch_protection.py \
  --repo clickour/social-pack-generator \
  --apply
```

Expected blocker on private repos without the required GitHub plan/visibility:

```text
HTTP 403
Upgrade to GitHub Pro or make this repository public to enable this feature.
```

If the API returns that blocker, keep `.github/branch-protection-main.json` as policy-as-file and do not claim remote enforcement.

## Non-actions

- no deployment
- no public staging host
- no DNS changes
- no platform publishing
- no GitHub secrets added
