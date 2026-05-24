#!/usr/bin/env python3
"""Apply the repository's branch protection policy.

Default mode is dry-run: print the exact GitHub API request body without making
network calls. Use --apply with GITHUB_TOKEN to perform the PUT request.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / ".github" / "branch-protection-main.json"


def emit(payload: dict[str, Any], *, stream: Any = sys.stdout, code: int = 0) -> int:
    print(json.dumps(payload, indent=2, ensure_ascii=False), file=stream)
    return code


def infer_repo() -> str | None:
    try:
        remote = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError:
        return None
    if remote.returncode != 0:
        return None
    url = remote.stdout.strip()
    if url.endswith(".git"):
        url = url[:-4]
    marker = "github.com"
    if marker not in url:
        return None
    tail = url.split(marker, 1)[1]
    tail = tail.lstrip(":/")
    parts = tail.split("/")
    if len(parts) < 2:
        return None
    return f"{parts[0]}/{parts[1]}"


def load_policy(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def api_payload(policy: dict[str, Any]) -> dict[str, Any]:
    return {
        "required_status_checks": policy["required_status_checks"],
        "enforce_admins": policy["enforce_admins"],
        "required_pull_request_reviews": policy["required_pull_request_reviews"],
        "restrictions": policy["restrictions"],
        "required_conversation_resolution": policy["required_conversation_resolution"],
        "allow_force_pushes": policy["allow_force_pushes"],
        "allow_deletions": policy["allow_deletions"],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Dry-run or apply GitHub branch protection from policy-as-file.")
    parser.add_argument("--policy", default=str(DEFAULT_POLICY), help="Path to branch protection policy JSON")
    parser.add_argument("--repo", help="GitHub owner/repo; defaults to origin remote")
    parser.add_argument("--apply", action="store_true", help="Perform the GitHub API PUT request")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    policy_path = Path(args.policy)
    try:
        policy = load_policy(policy_path)
    except (OSError, json.JSONDecodeError) as exc:
        return emit({"ok": False, "error": f"failed to read policy: {exc}"}, stream=sys.stderr, code=2)

    repo = args.repo or infer_repo()
    if not repo:
        return emit({"ok": False, "error": "unable to infer GitHub repo; pass --repo owner/repo"}, stream=sys.stderr, code=2)

    branch = policy["branch"]
    url = f"https://api.github.com/repos/{repo}/branches/{branch}/protection"
    payload = api_payload(policy)
    request_preview = {
        "ok": True,
        "dry_run": not args.apply,
        "method": "PUT",
        "url": url,
        "policy": str(policy_path),
        "payload": payload,
        "non_actions": policy.get("non_actions", []),
    }

    if not args.apply:
        return emit(request_preview)

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return emit({"ok": False, "error": "GITHUB_TOKEN is required when --apply is set"}, stream=sys.stderr, code=2)

    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="PUT",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            parsed = json.loads(body) if body else {}
            return emit({**request_preview, "ok": True, "dry_run": False, "status": response.status, "response": parsed})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed_body: Any = json.loads(body)
        except json.JSONDecodeError:
            parsed_body = body
        return emit(
            {
                **request_preview,
                "ok": False,
                "dry_run": False,
                "status": exc.code,
                "error": parsed_body,
                "result": "remote enforcement not applied",
            },
            stream=sys.stderr,
            code=1,
        )
    except urllib.error.URLError as exc:
        return emit({**request_preview, "ok": False, "dry_run": False, "error": str(exc)}, stream=sys.stderr, code=1)


if __name__ == "__main__":
    raise SystemExit(main())
