from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
NON_ACTIONS = [
    "no_provider_calls",
    "no_social_platform_publishing",
    "no_credential_storage",
    "no_public_hosting_or_dns_changes",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wait_for_health(base_url: str, timeout_seconds: int = 20) -> dict:
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with urlopen(f"{base_url}health", timeout=2) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # pragma: no cover - only used for live smoke retry timing
            last_error = exc
            time.sleep(0.25)
    raise RuntimeError(f"dashboard health did not become ready: {last_error}")


def clean_smoke_outputs(campaign_id: str) -> None:
    for path in [ROOT / "outputs" / campaign_id, ROOT / "outputs" / f"{campaign_id}.campaign.json"]:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


def phase_5d_browser_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    campaign_id = "dashboard-final-smoke-001"
    clean_smoke_outputs(campaign_id)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    base_url = f"http://127.0.0.1:{port}/"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "social_pack_dashboard.app:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 1100})
            page.goto(base_url)
            page.fill('input[name="campaign_id"]', campaign_id)
            page.fill('input[name="brand_name"]', "Dashboard Final Smoke Brand")
            page.fill('textarea[name="topic"]', "Finalize the localhost social pack dashboard")
            page.fill('input[name="output_root"]', "outputs")
            page.fill('input[name="campaign_path"]', f"outputs/{campaign_id}.campaign.json")
            page.click("#draftCampaign")
            page.wait_for_function("document.querySelector('#draftResult').textContent.includes('campaign_path')")
            page.click("#generatePack")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('prompt_evidence_ready')")
            page.click("#refreshStatus")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('workflow_state')")
            screenshot_path = evidence_dir / "dashboard-phase-5d-smoke.png"
            page.screenshot(path=str(screenshot_path), full_page=True)
            status_text = page.locator("#packStatus").inner_text()
            draft_text = page.locator("#draftResult").inner_text()
            generate_text = page.locator("#generateResult").inner_text()
            browser.close()
        pack_dir = ROOT / "outputs" / campaign_id
        manifest_path = pack_dir / "manifest.json"
        evidence_path = pack_dir / "QA" / "prompt-evidence.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        prompt_evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        result = {
            "ok": True,
            "phase": "Phase 5D browser smoke evidence",
            "base_url": base_url,
            "health": health,
            "campaign_id": campaign_id,
            "pack_dir": str(pack_dir),
            "screenshot": str(screenshot_path),
            "screenshot_sha256": sha256_file(screenshot_path),
            "pack_manifest": str(manifest_path),
            "pack_manifest_sha256": sha256_file(manifest_path),
            "prompt_evidence": str(evidence_path),
            "prompt_evidence_packet_count": len(prompt_evidence.get("prompt_evidence_packets", [])),
            "workflow_state_visible": "prompt_evidence_ready" in status_text,
            "draft_result_visible": "campaign_path" in draft_text,
            "generate_result_visible": "ok" in generate_text,
            "manifest_non_actions": manifest.get("non_actions", []),
            "non_actions": NON_ACTIONS,
        }
        evidence_json = evidence_dir / "dashboard-phase-5d-smoke.json"
        evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        result["evidence_json"] = str(evidence_json)
        return result
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:  # pragma: no cover - defensive cleanup
            process.kill()
            process.wait(timeout=5)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 5D localhost dashboard browser smoke.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--evidence-dir", default="outputs/dashboard-browser-smoke")
    args = parser.parse_args()
    result = phase_5d_browser_smoke(args.port, ROOT / args.evidence_dir)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
