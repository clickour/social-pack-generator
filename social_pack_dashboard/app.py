from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import __version__
from .cli_bridge import CliBridgeError, run_social_pack
from .registry_reader import ROOT, load_json, read_registries

DASHBOARD_NON_ACTIONS = [
    "no provider calls",
    "no social platform publishing",
    "no credential storage",
    "no production service changes",
    "no public hosting or DNS changes",
]
DEFAULT_HOST = "127.0.0.1"


class CampaignDraftRequest(BaseModel):
    campaign_id: str
    brand_name: str
    topic: str
    preset: str = "custom"
    platforms: list[str] = Field(default_factory=list)
    output: str


class PackGenerateRequest(BaseModel):
    campaign_path: str
    output_root: str = "outputs"
    render_html: bool = True


def repo_head() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def dashboard_health() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "social-pack-dashboard",
        "version": __version__,
        "repo_head": repo_head(),
        "bind_host": DEFAULT_HOST,
        "public_exposure_enabled": False,
        "non_actions": DASHBOARD_NON_ACTIONS,
    }


def _http_error(exc: CliBridgeError) -> HTTPException:
    return HTTPException(
        status_code=400,
        detail={
            "ok": False,
            "error": str(exc),
            "returncode": exc.returncode,
            "stdout": exc.stdout,
            "stderr": exc.stderr,
            "non_actions": DASHBOARD_NON_ACTIONS,
        },
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Social Pack Dashboard", version=__version__)
    app.state.bind_host = DEFAULT_HOST
    app.state.public_exposure_enabled = False

    @app.get("/", response_class=HTMLResponse)
    def dashboard_index() -> HTMLResponse:
        prototype = ROOT / "web" / "dashboard-prototype.html"
        return HTMLResponse(prototype.read_text(encoding="utf-8"))

    @app.get("/health")
    def health() -> dict[str, Any]:
        return dashboard_health()

    @app.get("/api/registries")
    def registries() -> dict[str, Any]:
        payload = read_registries()
        payload["non_actions"] = DASHBOARD_NON_ACTIONS
        return payload

    @app.post("/api/campaigns/draft")
    def campaign_draft(request: CampaignDraftRequest) -> dict[str, Any]:
        args = [
            "new-campaign",
            "--campaign-id",
            request.campaign_id,
            "--brand-name",
            request.brand_name,
            "--topic",
            request.topic,
            "--preset",
            request.preset,
            "--output",
            request.output,
        ]
        if request.platforms:
            args.extend(["--platforms", ",".join(request.platforms)])
        try:
            payload = run_social_pack(args)
        except CliBridgeError as exc:
            raise _http_error(exc) from exc
        return {
            "ok": True,
            "campaign_id": request.campaign_id,
            "campaign_path": str(Path(request.output)),
            "cli_result": payload,
            "non_actions": DASHBOARD_NON_ACTIONS,
        }

    @app.post("/api/packs/generate")
    def pack_generate(request: PackGenerateRequest) -> dict[str, Any]:
        args = ["generate", request.campaign_path, "--output-root", request.output_root, "--dry-run"]
        if request.render_html:
            args.append("--render-html")
        try:
            payload = run_social_pack(args)
        except CliBridgeError as exc:
            raise _http_error(exc) from exc
        return {"ok": True, "cli_result": payload, "non_actions": DASHBOARD_NON_ACTIONS}

    @app.get("/api/packs/{campaign_id}/status")
    def pack_status(campaign_id: str, output_root: str = Query(default="outputs")) -> dict[str, Any]:
        pack_dir = Path(output_root) / campaign_id
        manifest_path = pack_dir / "manifest.json"
        if not manifest_path.exists():
            raise HTTPException(status_code=404, detail={"ok": False, "error": "pack manifest not found"})
        manifest = load_json(manifest_path)
        evidence_path = pack_dir / "QA" / "prompt-evidence.json"
        prompt_evidence = load_json(evidence_path) if evidence_path.exists() else None
        if prompt_evidence:
            prompt_evidence = dict(prompt_evidence)
            prompt_evidence["packet_count"] = len(prompt_evidence.get("prompt_evidence_packets", []))
            state = "prompt_evidence_ready"
        elif manifest.get("render_html"):
            state = "pack_generated"
        else:
            state = "draft"
        return {
            "ok": True,
            "campaign_id": campaign_id,
            "pack_dir": str(pack_dir),
            "workflow_state": state,
            "manifest": manifest,
            "prompt_evidence": prompt_evidence,
            "non_actions": DASHBOARD_NON_ACTIONS,
        }

    return app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the local Social Pack dashboard shell.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if args.host != DEFAULT_HOST:
        parser.error("dashboard shell is localhost-only; use --host 127.0.0.1")
    import uvicorn

    uvicorn.run("social_pack_dashboard.app:create_app", factory=True, host=DEFAULT_HOST, port=args.port)


if __name__ == "__main__":
    main()
