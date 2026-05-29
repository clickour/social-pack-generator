from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from social_pack_dashboard.outputs_cleanup import apply_cleanup, plan_cleanup
from social_pack_dashboard.outputs_maintenance import build_report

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
SUPPORTED_UI_LANGUAGES = ["zh-TW", "ja", "en"]
SUPPORTED_PROMPT_LANGUAGES = ["zh-TW", "ja", "en"]
DEFAULT_UI_LANGUAGE = "zh-TW"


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


class PackBundleRequest(BaseModel):
    campaign_path: str
    output_root: str = "outputs"
    renderer: str = "pillow-placeholder"
    force: bool = True


class BatchGenerateRequest(BaseModel):
    batch_path: str
    output_root: str = "outputs"
    render_html: bool = True
    dry_run: bool = True
    force: bool = False


class BatchRunRequest(BaseModel):
    batch_path: str
    output_root: str = "outputs"
    renderer: str = "pillow-placeholder"
    force: bool = False


class PackDirRequest(BaseModel):
    pack_dir: str


class ExportImagePromptsRequest(PackDirRequest):
    format: str = "json"
    output: str | None = None
    platforms: list[str] = Field(default_factory=list)


class AttachGeneratedImageRequest(PackDirRequest):
    platform: str
    source: str
    provider: str = "manual"
    handoff_json: str | None = None
    force: bool = False


class AttachMasterImageRequest(PackDirRequest):
    source: str
    identity_lock: str = "product-sku"
    force: bool = False


class PrepareRasterPreviewsRequest(PackDirRequest):
    platforms: list[str] = Field(default_factory=list)
    visual_style: str = "watercolor_illustration"
    headline: str | None = None
    body: str | None = None
    tag: str | None = None


class RenderPngRequest(PackDirRequest):
    renderer: str = "pillow-placeholder"


class GenerateEffectImagesRequest(PackDirRequest):
    provider: str = "mock"
    platforms: list[str] = Field(default_factory=list)
    handoff_output: str = "handoff"
    generated_output: str = "generated"
    command_template: str | None = None
    renderer: str = "playwright"
    visual_style: str = "watercolor_illustration"
    headline: str | None = None
    body: str | None = None
    tag: str | None = None
    force: bool = True


class OutputsCleanupApplyRequest(BaseModel):
    output_root: str = "outputs"
    max_age_days: int = 30
    apply: bool = False
    candidate_ids: list[str] = Field(default_factory=list)
    evidence_output: str | None = None


class ExportZipRequest(PackDirRequest):
    output: str | None = None
    force: bool = False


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
        "supported_ui_languages": SUPPORTED_UI_LANGUAGES,
        "supported_prompt_languages": SUPPORTED_PROMPT_LANGUAGES,
        "default_ui_language": DEFAULT_UI_LANGUAGE,
        "non_actions": DASHBOARD_NON_ACTIONS,
    }


def _probe_comfyui_endpoint(endpoint: str, *, timeout: float = 2.0) -> dict[str, Any]:
    url = f"http://{endpoint}/system_stats"
    try:
        with urllib_request.urlopen(url, timeout=timeout) as response:
            status_code = getattr(response, "status", None) or response.getcode()
        return {
            "reachable": True,
            "status": "ok",
            "detail": f"HTTP {status_code}",
            "url": url,
        }
    except urllib_error.HTTPError as exc:
        return {
            "reachable": True,
            "status": "http_error",
            "detail": f"HTTP {exc.code}",
            "url": url,
        }
    except Exception as exc:
        return {
            "reachable": False,
            "status": "unreachable",
            "detail": str(exc),
            "url": url,
        }


def effect_image_provider_status() -> dict[str, Any]:
    from social_pack.cli import CliError as SocialPackCliError
    from social_pack.cli import comfyui_provider_config

    payload: dict[str, Any] = {
        "ok": True,
        "recommended_provider": "comfyui",
        "provider_status": "ready",
        "providers": {
            "mock": {
                "available": True,
                "summary": "deterministic local demo",
            },
            "command": {
                "available": True,
                "summary": "custom bridge template",
            },
            "comfyui": {
                "configured": False,
                "provider_mode": None,
                "endpoint": os.environ.get("SOCIAL_PACK_COMFYUI_ENDPOINT", "127.0.0.1:8188").strip() or "127.0.0.1:8188",
                "checkpoint": os.environ.get("SOCIAL_PACK_COMFYUI_CHECKPOINT", "v1-5-pruned-emaonly.safetensors").strip() or "v1-5-pruned-emaonly.safetensors",
                "bridge_script": os.environ.get("SOCIAL_PACK_COMFYUI_BRIDGE_SCRIPT", "tools/generate_effect_image.py").strip() or "tools/generate_effect_image.py",
                "workflow_json": os.environ.get("SOCIAL_PACK_COMFYUI_WORKFLOW_JSON", "").strip() or None,
                "probe": None,
            },
        },
        "non_actions": ["no image generation invoked", *DASHBOARD_NON_ACTIONS],
    }
    try:
        config = comfyui_provider_config()
    except SocialPackCliError as exc:
        payload["provider_status"] = "invalid_config"
        payload["providers"]["comfyui"]["config_error"] = str(exc)
        return payload

    comfyui = payload["providers"]["comfyui"]
    comfyui.update({
        "configured": True,
        "provider_mode": config["provider_mode"],
        "endpoint": config["endpoint"],
        "checkpoint": config["checkpoint"],
        "bridge_script": config["bridge_script"],
        "workflow_json": config["workflow_json"],
    })
    if config["provider_mode"] == "mock":
        comfyui["probe"] = {
            "reachable": True,
            "status": "mock_mode",
            "detail": "provider bridge is in mock mode; no live ComfyUI probe required",
            "url": f"http://{config['endpoint']}/system_stats",
        }
        payload["provider_status"] = "mock_mode"
        return payload

    probe = _probe_comfyui_endpoint(str(config["endpoint"]), timeout=min(float(config["timeout"]), 2.0))
    comfyui["probe"] = probe
    payload["provider_status"] = "ready" if probe.get("reachable") else "offline"
    return payload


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


def _cli_response(args: list[str], *, allowed_returncodes: set[int] | None = None) -> dict[str, Any]:
    try:
        payload = run_social_pack(args, allowed_returncodes=allowed_returncodes)
    except CliBridgeError as exc:
        raise _http_error(exc) from exc
    return {"ok": True, "cli_args": args, "cli_result": payload, "non_actions": DASHBOARD_NON_ACTIONS}


def _pack_dir_from_output_root(campaign_id: str, output_root: str) -> Path:
    return Path(output_root) / campaign_id


def _artifact_summary(pack_dir: Path) -> dict[str, Any]:
    manifest_path = pack_dir / "manifest.json"
    manifest = load_json(manifest_path) if manifest_path.exists() else {}
    final_artifact = manifest.get("final_artifact", {}) if isinstance(manifest, dict) else {}
    zip_path = pack_dir.with_suffix(".zip")
    if final_artifact.get("path"):
        candidate = Path(str(final_artifact["path"]))
        zip_path = (pack_dir / candidate).resolve() if not candidate.is_absolute() else candidate
    contact_sheet = pack_dir / "QA" / "contact-sheet.html"
    return {
        "manifest": {"path": str(manifest_path), "exists": manifest_path.exists()},
        "contact_sheet": {"path": str(contact_sheet), "exists": contact_sheet.exists()},
        "zip": {"path": str(zip_path), "exists": zip_path.exists()},
    }


def _artifact_path(pack_dir: Path, kind: str) -> Path:
    artifacts = _artifact_summary(pack_dir)
    if kind not in artifacts:
        raise HTTPException(status_code=400, detail={"ok": False, "error": f"unknown artifact kind: {kind}"})
    path = Path(artifacts[kind]["path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail={"ok": False, "error": f"artifact not found: {kind}"})
    return path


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

    @app.get("/api/providers/effect-image-status")
    def provider_effect_image_status() -> dict[str, Any]:
        return effect_image_provider_status()

    @app.get("/api/maintenance/outputs")
    def outputs_maintenance(
        request: Request,
        output_root: str = Query(default="outputs"),
        max_age_days: int = Query(default=30, ge=1),
    ) -> dict[str, Any]:
        forbidden_apply_params = {"apply", "delete", "cleanup", "confirm"}
        present = sorted(forbidden_apply_params & set(request.query_params.keys()))
        if present:
            raise HTTPException(
                status_code=400,
                detail={
                    "ok": False,
                    "error": f"outputs maintenance endpoint is report-only; unsupported apply-like params: {','.join(present)}",
                    "mode": "report-only",
                    "non_actions": ["no deletion performed", *DASHBOARD_NON_ACTIONS],
                },
            )
        report = build_report(Path(output_root), max_age_days)
        plan = plan_cleanup(Path(output_root), max_age_days)
        report["cleanup_candidates"] = plan.get("delete_candidates", [])
        report["delete_candidates"] = plan.get("delete_candidates", [])
        report["tool"] = "internal_outputs_report"
        report["mode"] = "report-only"
        report["dashboard_endpoint"] = "GET /api/maintenance/outputs"
        report["rollback_notes"] = plan.get("rollback_notes", [])
        report["non_actions"] = list(dict.fromkeys([*report.get("non_actions", []), *DASHBOARD_NON_ACTIONS]))
        return report

    @app.post("/api/maintenance/outputs/apply")
    def outputs_maintenance_apply(request: OutputsCleanupApplyRequest) -> dict[str, Any]:
        missing: list[str] = []
        if not request.candidate_ids:
            missing.append("candidate_ids")
        if not request.evidence_output:
            missing.append("evidence_output")
        if not request.apply:
            missing.append("apply=true")
        if missing:
            raise HTTPException(
                status_code=400,
                detail={
                    "ok": False,
                    "error": f"outputs cleanup apply requires explicit approval fields: {', '.join(missing)}",
                    "non_actions": ["explicit approval required", *DASHBOARD_NON_ACTIONS],
                },
            )
        try:
            payload = apply_cleanup(Path(request.output_root), request.max_age_days, request.candidate_ids, Path(request.evidence_output or ""))
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail={
                    "ok": False,
                    "error": str(exc),
                    "non_actions": ["explicit approval required", *DASHBOARD_NON_ACTIONS],
                },
            ) from exc
        payload["dashboard_endpoint"] = "POST /api/maintenance/outputs/apply"
        payload["non_actions"] = list(dict.fromkeys([*payload.get("non_actions", []), *DASHBOARD_NON_ACTIONS]))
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

    @app.post("/api/packs/bundle")
    def pack_bundle(request: PackBundleRequest) -> dict[str, Any]:
        args = ["bundle", request.campaign_path, "--output-root", request.output_root, "--renderer", request.renderer]
        if request.force:
            args.append("--force")
        return _cli_response(args)

    @app.post("/api/batches/generate")
    def batch_generate(request: BatchGenerateRequest) -> dict[str, Any]:
        args = ["batch-generate", request.batch_path, "--output-root", request.output_root]
        if request.dry_run:
            args.append("--dry-run")
        if request.render_html:
            args.append("--render-html")
        if request.force:
            args.append("--force")
        return _cli_response(args, allowed_returncodes={0, 1})

    @app.post("/api/batches/run")
    def batch_run(request: BatchRunRequest) -> dict[str, Any]:
        args = ["batch-run", request.batch_path, "--output-root", request.output_root, "--renderer", request.renderer]
        if request.force:
            args.append("--force")
        return _cli_response(args, allowed_returncodes={0, 1})

    @app.get("/api/batches/{batch_id}/status")
    def batch_status(batch_id: str, output_root: str = Query(default="outputs")) -> dict[str, Any]:
        report_path = Path(output_root) / "_batches" / batch_id / "batch-summary.json"
        if not report_path.exists():
            raise HTTPException(status_code=404, detail={"ok": False, "error": "batch report not found"})
        report = load_json(report_path)
        return {
            "ok": True,
            "batch_id": batch_id,
            "batch_status": report.get("batch_status"),
            "summary": report.get("summary"),
            "items": report.get("items", []),
            "report": {"path": str(report_path), "exists": True},
            "execution_policy": report.get("execution_policy", "local_batch_generate_only"),
            "non_actions": DASHBOARD_NON_ACTIONS,
        }

    @app.post("/api/packs/inspect-evidence")
    def pack_inspect_evidence(request: PackDirRequest) -> dict[str, Any]:
        return _cli_response(["inspect-evidence", request.pack_dir], allowed_returncodes={0, 1})

    @app.post("/api/packs/export-image-prompts")
    def pack_export_image_prompts(request: ExportImagePromptsRequest) -> dict[str, Any]:
        args = ["export-image-prompts", request.pack_dir, "--format", request.format]
        if request.output:
            args.extend(["--output", request.output])
        if request.platforms:
            args.extend(["--platforms", ",".join(request.platforms)])
        return _cli_response(args)

    @app.post("/api/packs/attach-generated-image")
    def pack_attach_generated_image(request: AttachGeneratedImageRequest) -> dict[str, Any]:
        args = [
            "attach-generated-image",
            request.pack_dir,
            "--platform",
            request.platform,
            "--source",
            request.source,
            "--provider",
            request.provider,
        ]
        if request.handoff_json:
            args.extend(["--handoff-json", request.handoff_json])
        if request.force:
            args.append("--force")
        return _cli_response(args)

    @app.post("/api/packs/attach-master-image")
    def pack_attach_master_image(request: AttachMasterImageRequest) -> dict[str, Any]:
        args = [
            "attach-master-image",
            request.pack_dir,
            "--source",
            request.source,
            "--identity-lock",
            request.identity_lock,
        ]
        if request.force:
            args.append("--force")
        return _cli_response(args)

    @app.post("/api/packs/render-reference-crops")
    def pack_render_reference_crops(request: PackDirRequest) -> dict[str, Any]:
        return _cli_response(["render-reference-crops", request.pack_dir])

    @app.post("/api/packs/prepare-raster-previews")
    def pack_prepare_raster_previews(request: PrepareRasterPreviewsRequest) -> dict[str, Any]:
        args = ["prepare-raster-previews", request.pack_dir, "--visual-style", request.visual_style]
        if request.platforms:
            args.extend(["--platforms", ",".join(request.platforms)])
        if request.headline:
            args.extend(["--headline", request.headline])
        if request.body:
            args.extend(["--body", request.body])
        if request.tag:
            args.extend(["--tag", request.tag])
        return _cli_response(args)

    @app.post("/api/packs/render-png")
    def pack_render_png(request: RenderPngRequest) -> dict[str, Any]:
        return _cli_response(["render-png", request.pack_dir, "--renderer", request.renderer])

    @app.post("/api/packs/generate-effect-images")
    def pack_generate_effect_images(request: GenerateEffectImagesRequest) -> dict[str, Any]:
        args = [
            "generate-effect-images",
            request.pack_dir,
            "--provider",
            request.provider,
            "--handoff-output",
            request.handoff_output,
            "--generated-output",
            request.generated_output,
            "--renderer",
            request.renderer,
            "--visual-style",
            request.visual_style,
        ]
        if request.platforms:
            args.extend(["--platforms", ",".join(request.platforms)])
        if request.command_template:
            args.extend(["--command-template", request.command_template])
        if request.headline:
            args.extend(["--headline", request.headline])
        if request.body:
            args.extend(["--body", request.body])
        if request.tag:
            args.extend(["--tag", request.tag])
        if request.force:
            args.append("--force")
        return _cli_response(args, allowed_returncodes={0, 1})

    @app.post("/api/packs/contact-sheet")
    def pack_contact_sheet(request: PackDirRequest) -> dict[str, Any]:
        return _cli_response(["gen-contact-sheet", request.pack_dir])

    @app.post("/api/packs/export-zip")
    def pack_export_zip(request: ExportZipRequest) -> dict[str, Any]:
        args = ["export-zip", request.pack_dir]
        if request.output:
            args.extend(["--output", request.output])
        if request.force:
            args.append("--force")
        return _cli_response(args)

    @app.post("/api/packs/inspect")
    def pack_inspect(request: PackDirRequest) -> dict[str, Any]:
        return _cli_response(["inspect", request.pack_dir], allowed_returncodes={0, 1})

    @app.get("/api/packs/{campaign_id}/artifact")
    def pack_artifact(campaign_id: str, kind: str, output_root: str = Query(default="outputs")) -> FileResponse:
        pack_dir = _pack_dir_from_output_root(campaign_id, output_root)
        path = _artifact_path(pack_dir, kind)
        media_type = {
            "contact_sheet": "text/html",
            "manifest": "application/json",
            "zip": "application/zip",
        }[kind]
        if kind == "contact_sheet":
            return FileResponse(path, media_type=media_type)
        return FileResponse(path, media_type=media_type, filename=path.name)

    @app.get("/api/packs/{campaign_id}/status")
    def pack_status(campaign_id: str, output_root: str = Query(default="outputs")) -> dict[str, Any]:
        pack_dir = _pack_dir_from_output_root(campaign_id, output_root)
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
        artifacts = _artifact_summary(pack_dir)
        reference_lock_path = pack_dir / "QA" / "reference-lock.json"
        reference_lock = {
            "path": str(reference_lock_path),
            "exists": reference_lock_path.exists(),
            "crop_count": len((manifest.get("reference_crops") or {}).get("crops", [])),
        }
        readiness = {"handoff_ready": False, "inspect": None}
        if artifacts["zip"]["exists"]:
            try:
                inspect_payload = run_social_pack(["inspect", str(pack_dir)], allowed_returncodes={0, 1})
            except CliBridgeError:
                inspect_payload = None
            readiness = {"handoff_ready": bool(inspect_payload and inspect_payload.get("handoff_ready")), "inspect": inspect_payload}
            if readiness["handoff_ready"]:
                state = "handoff_ready"
        elif artifacts["contact_sheet"]["exists"]:
            state = "qa_ready"
        elif manifest.get("reference_crops"):
            state = "reference_crops_ready"
        elif manifest.get("reference_lock"):
            state = "reference_locked"
        elif manifest.get("rendered_pngs"):
            state = "rendered"
        return {
            "ok": True,
            "campaign_id": campaign_id,
            "pack_dir": str(pack_dir),
            "workflow_state": state,
            "manifest": manifest,
            "reference_lock": reference_lock,
            "prompt_evidence": prompt_evidence,
            "artifacts": artifacts,
            "readiness": readiness,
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
