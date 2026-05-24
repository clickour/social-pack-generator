# Branch Protection Policy — main

This repository should protect `main` with the exact GitHub Actions check observed after the first pushed CI workflow run.

## Required rule

- Branch: `main`
- Workflow: `CI`
- Required status check: `Local quality gates`
- Status checks should require the branch to be up to date before merging.
- Pull requests should require at least 1 approving review.
- Stale reviews should be dismissed after new commits.
- Conversations should be resolved before merge.
- Force pushes should be disabled.
- Branch deletions should be disabled.

The machine-readable policy-as-file is:

```text
.github/branch-protection-main.json
```

## Remote CI evidence

Evidence collected for the CI workflow commit:

```text
Commit: a46a1dc0ace59a4d2fe7ddea2df86bc5ab77fa7f
Workflow: CI
Run: https://github.com/clickour/social-pack-generator/actions/runs/26362237511
Run status: completed
Run conclusion: success
Exact check-run name: Local quality gates
Check-run URL: https://github.com/clickour/social-pack-generator/actions/runs/26362237511/job/77599687530
```

Use the exact check-run name above when configuring required status checks. Do not guess or rename it.

## Branch protection API attempt

The branch protection apply attempt was made after recording the exact check-run name.

```text
HTTP 403
Upgrade to GitHub Pro or make this repository public to enable this feature.
```

Result: Policy-as-file active; remote enforcement not applied.

## Non-actions

- No deployment
- No public staging host
- No DNS changes
- No platform publishing
- No GitHub secrets added

## Enforcement note

Use the dry-run helper before any remote apply attempt:

```bash
python scripts/apply_branch_protection.py --repo clickour/social-pack-generator
```

When repository plan/visibility/permissions allow it, apply with an explicit token and opt-in flag:

```bash
GITHUB_TOKEN=<repo-admin-token> python scripts/apply_branch_protection.py --repo clickour/social-pack-generator --apply
```

If the GitHub API rejects branch protection due to repository plan, permissions, or private-repository limitations, this file remains the policy-as-file. Do not claim enforcement until the remote branch protection API confirms it.
