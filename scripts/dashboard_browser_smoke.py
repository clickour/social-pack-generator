from __future__ import annotations

import argparse
import hashlib
import json
import os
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
    for path in [
        ROOT / "outputs" / campaign_id,
        ROOT / "outputs" / f"{campaign_id}.campaign.json",
        ROOT / "outputs" / f"{campaign_id}.zip",
    ]:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


def start_dashboard_process(port: int) -> subprocess.Popen[str]:
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(ROOT) if not existing_pythonpath else f"{ROOT}:{existing_pythonpath}"
    return subprocess.Popen(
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
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def stop_dashboard_process(process: subprocess.Popen[str]) -> None:
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:  # pragma: no cover - defensive cleanup
        process.kill()
        process.wait(timeout=5)


def create_smoke_png(path: Path, size: tuple[int, int] = (1080, 1350)) -> None:
    from PIL import Image, ImageDraw

    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", size, color=(240, 224, 194))
    draw = ImageDraw.Draw(image)
    width, height = size
    draw.rectangle((40, 40, width - 40, height - 40), outline=(92, 64, 38), width=8)
    draw.ellipse((width // 2 - 190, height // 2 - 230, width // 2 + 190, height // 2 + 150), fill=(126, 169, 132), outline=(58, 84, 61), width=6)
    draw.text((90, 100), "Phase 11 dashboard smoke", fill=(54, 38, 24))
    image.save(path)


def make_old(path: Path, days: int = 45) -> None:
    old = time.time() - days * 24 * 3600
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    if path.is_dir():
        for child in path.rglob("*"):
            child.touch(exist_ok=True)
            os.utime(child, (old, old))
    os.utime(path, (old, old))


def phase_5d_browser_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    campaign_id = "dashboard-final-smoke-001"
    clean_smoke_outputs(campaign_id)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    base_url = f"http://127.0.0.1:{port}/"
    process = start_dashboard_process(port)
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 1100})
            page.goto(base_url)
            page.fill('input[name="campaign_id"]', campaign_id)
            page.fill('input[name="brand_name"]', "Dashboard Final Smoke Brand")
            page.fill('textarea[name="topic"]', "Finalize the localhost social pack dashboard")
            page.evaluate("(payload) => { document.querySelector('input[name=\"output_root\"]').value = payload.output_root; document.querySelector('input[name=\"campaign_path\"]').value = payload.campaign_path; }", {"output_root": "outputs", "campaign_path": f"outputs/{campaign_id}.campaign.json"})
            page.click("#draftCampaign")
            page.wait_for_function("document.querySelector('#draftResult').textContent.includes('campaign_path')")
            page.click("#generatePack")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('workflow_state')", timeout=120000)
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
        stop_dashboard_process(process)


def phase_11_full_dashboard_handoff_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    campaign_id = "dashboard-phase11-smoke-001"
    clean_smoke_outputs(campaign_id)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    generated_image = evidence_dir / "phase11-generated-instagram-carousel.png"
    create_smoke_png(generated_image)
    base_url = f"http://127.0.0.1:{port}/"
    process = start_dashboard_process(port)
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1500, "height": 1250})
            page.goto(base_url)
            page.fill('input[name="campaign_id"]', campaign_id)
            page.fill('input[name="brand_name"]', "Dashboard Phase 11 Brand")
            page.fill('textarea[name="topic"]', "Complete full dashboard handoff smoke")
            page.evaluate("(payload) => { document.querySelector('input[name=\"output_root\"]').value = payload.output_root; document.querySelector('input[name=\"campaign_path\"]').value = payload.campaign_path; }", {"output_root": "outputs", "campaign_path": f"outputs/{campaign_id}.campaign.json"})
            page.wait_for_selector('input[name="platforms"][value="ig-carousel"]')
            page.evaluate("""
                () => document.querySelectorAll('input[name="platforms"]').forEach((item) => { item.checked = false; })
            """)
            page.check('input[name="platforms"][value="ig-carousel"]')
            draft_payload = page.evaluate("""
                async () => await draftCampaignFromForm()
            """)
            if not draft_payload.get("ok"):
                raise RuntimeError(json.dumps(draft_payload, indent=2, sort_keys=True))
            bundle_payload = page.evaluate("""
                async () => await generatePackFromDraft()
            """)
            if not bundle_payload.get("ok"):
                raise RuntimeError(json.dumps(bundle_payload, indent=2, sort_keys=True))

            page.click('[data-nav="evidence"]')
            page.fill('input[name="handoff_output"]', "handoff")
            page.fill('input[name="generated_image_platform"]', "instagram_carousel")
            page.fill('input[name="generated_image_source"]', str(generated_image))
            page.click("#inspectEvidence")
            page.wait_for_function("document.querySelector('#evidenceResult').textContent.includes('evidence_ready')")
            page.click("#exportPrompts")
            page.wait_for_function("document.querySelector('#evidenceResult').textContent.includes('handoff_count')")
            page.click("#attachGeneratedImage")
            page.wait_for_function("document.querySelector('#evidenceResult').textContent.includes('generated_asset')")

            page.click('[data-nav="qa"]')
            page.fill('input[name="raster_platforms"]', "instagram_carousel")
            page.select_option('select[name="render_renderer"]', "pillow-placeholder")
            page.click("#prepareRasterPreviews")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('prepared_count')")
            page.click("#renderPng")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('rendered_pngs')")
            page.click("#generateContactSheet")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('contact-sheet.html')")

            page.click('[data-nav="handoff"]')
            page.click("#exportZip")
            page.wait_for_function("document.querySelector('#inspectViewer').textContent.includes('final_artifact_hash')")
            page.click("#inspectPack")
            page.wait_for_function("document.querySelector('#inspectViewer').textContent.includes('handoff_ready')")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('handoff_ready')")
            screenshot_path = evidence_dir / "phase11-dashboard-full-smoke.png"
            page.screenshot(path=str(screenshot_path), full_page=True)
            status_text = page.locator("#packStatus").inner_text()
            inspect_text = page.locator("#inspectViewer").inner_text()
            artifact_links_visible = all(
                page.locator(selector).count() == 1
                for selector in ['[data-artifact-link="contact_sheet"]', '[data-artifact-link="manifest"]', '[data-artifact-link="zip"]']
            )
            browser.close()

        pack_dir = ROOT / "outputs" / campaign_id
        manifest_path = pack_dir / "manifest.json"
        contact_sheet = pack_dir / "QA" / "contact-sheet.html"
        zip_path = ROOT / "outputs" / f"{campaign_id}.zip"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        result = {
            "ok": True,
            "phase": "Phase 11 full dashboard handoff smoke",
            "base_url": base_url,
            "health": health,
            "campaign_id": campaign_id,
            "pack_dir": str(pack_dir),
            "screenshot": str(screenshot_path),
            "screenshot_sha256": sha256_file(screenshot_path),
            "manifest": str(manifest_path),
            "manifest_sha256": sha256_file(manifest_path),
            "contact_sheet": str(contact_sheet),
            "contact_sheet_sha256": sha256_file(contact_sheet),
            "zip": str(zip_path),
            "zip_sha256": sha256_file(zip_path),
            "generated_image": str(generated_image),
            "generated_image_sha256": sha256_file(generated_image),
            "handoff_ready_visible": "handoff_ready" in status_text and "true" in inspect_text.lower(),
            "artifact_links_visible": artifact_links_visible,
            "workflow_state_visible": "handoff_ready" in status_text,
            "manifest_non_actions": manifest.get("non_actions", []),
            "non_actions": NON_ACTIONS,
        }
        evidence_json = evidence_dir / "phase11-dashboard-full-smoke.json"
        evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        result["evidence_json"] = str(evidence_json)
        return result
    finally:
        stop_dashboard_process(process)


def phase_14_reference_lock_dashboard_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    campaign_id = "dashboard-phase14-reference-lock-001"
    clean_smoke_outputs(campaign_id)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    master_reference = evidence_dir / "phase14-master-reference.png"
    create_smoke_png(master_reference, size=(1200, 900))
    base_url = f"http://127.0.0.1:{port}/"
    process = start_dashboard_process(port)
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1500, "height": 1250})
            page.goto(base_url)
            page.fill('input[name="campaign_id"]', campaign_id)
            page.fill('input[name="brand_name"]', "Dashboard Phase 14 Product Brand")
            page.select_option('select[name="preset"]', "food_beverage")
            page.fill('textarea[name="topic"]', "Reference-lock product SKU consistency dashboard smoke")
            page.evaluate("(payload) => { document.querySelector('input[name=\"output_root\"]').value = payload.output_root; document.querySelector('input[name=\"campaign_path\"]').value = payload.campaign_path; }", {"output_root": "outputs", "campaign_path": f"outputs/{campaign_id}.campaign.json"})
            page.wait_for_selector('input[name="platforms"][value="ig-carousel"]')
            page.evaluate("""
                () => document.querySelectorAll('input[name="platforms"]').forEach((item) => { item.checked = false; })
            """)
            for alias in ["ig-carousel", "ig-story"]:
                page.check(f'input[name="platforms"][value="{alias}"]')
            page.click("#draftCampaign")
            page.wait_for_function("document.querySelector('#draftResult').textContent.includes('campaign_path')")
            page.click("#generatePack")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('workflow_state')", timeout=120000)

            page.click('[data-nav="evidence"]')
            page.fill('input[name="master_image_source"]', str(master_reference))
            page.select_option('select[name="identity_lock"]', "product-sku")
            page.click("#attachMasterImage")
            page.wait_for_function("document.querySelector('#evidenceResult').textContent.includes('reference_lock_path')")
            status_after_reference_lock = page.evaluate("""
                async () => await refreshPackStatus()
            """)
            if not status_after_reference_lock.get("reference_lock", {}).get("exists"):
                raise RuntimeError(json.dumps(status_after_reference_lock, indent=2, sort_keys=True))
            reference_locked_text = page.locator("#packStatus").inner_text()
            page.click("#renderReferenceCrops")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('crop_count')")
            status_after_reference_crops = page.evaluate("""
                async () => await refreshPackStatus()
            """)
            if status_after_reference_crops.get("reference_lock", {}).get("crop_count", 0) < 1:
                raise RuntimeError(json.dumps(status_after_reference_crops, indent=2, sort_keys=True))
            reference_crops_text = page.locator("#packStatus").inner_text()

            page.click('[data-nav="qa"]')
            page.select_option('select[name="render_renderer"]', "pillow-placeholder")
            page.click("#renderPng")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('rendered_pngs')")
            page.click("#generateContactSheet")
            page.wait_for_function("document.querySelector('#qaViewer').textContent.includes('contact-sheet.html')")

            page.click('[data-nav="handoff"]')
            page.click("#exportZip")
            page.wait_for_function("document.querySelector('#inspectViewer').textContent.includes('final_artifact_hash')")
            page.click("#inspectPack")
            page.wait_for_function("document.querySelector('#inspectViewer').textContent.includes('handoff_ready')")
            page.wait_for_function("document.querySelector('#packStatus').textContent.includes('handoff_ready')")
            screenshot_path = evidence_dir / "phase14-reference-lock-dashboard-smoke.png"
            page.screenshot(path=str(screenshot_path), full_page=True)
            status_text = page.locator("#packStatus").inner_text()
            inspect_text = page.locator("#inspectViewer").inner_text()
            browser.close()

        pack_dir = ROOT / "outputs" / campaign_id
        manifest_path = pack_dir / "manifest.json"
        reference_lock_path = pack_dir / "QA" / "reference-lock.json"
        contact_sheet = pack_dir / "QA" / "contact-sheet.html"
        zip_path = ROOT / "outputs" / f"{campaign_id}.zip"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        reference_crops = manifest.get("reference_crops", {})
        result = {
            "ok": True,
            "phase": "Phase 14 reference-lock dashboard smoke",
            "base_url": base_url,
            "health": health,
            "campaign_id": campaign_id,
            "pack_dir": str(pack_dir),
            "screenshot": str(screenshot_path),
            "screenshot_sha256": sha256_file(screenshot_path),
            "manifest": str(manifest_path),
            "manifest_sha256": sha256_file(manifest_path),
            "reference_lock": str(reference_lock_path),
            "reference_lock_sha256": sha256_file(reference_lock_path),
            "master_reference": str(master_reference),
            "master_reference_sha256": sha256_file(master_reference),
            "reference_crop_count": len(reference_crops.get("crops", [])),
            "reference_crops_no_blur_padding": reference_crops.get("no_blur_padding") is True,
            "contact_sheet": str(contact_sheet),
            "contact_sheet_sha256": sha256_file(contact_sheet),
            "zip": str(zip_path),
            "zip_sha256": sha256_file(zip_path),
            "reference_locked_visible": '"exists": true' in reference_locked_text,
            "reference_crops_ready_visible": '"crop_count":' in reference_crops_text and '"crop_count": 0' not in reference_crops_text,
            "handoff_ready_visible": "handoff_ready" in status_text and "true" in inspect_text.lower(),
            "manifest_non_actions": manifest.get("non_actions", []),
            "non_actions": NON_ACTIONS,
        }
        evidence_json = evidence_dir / "phase14-reference-lock-dashboard-smoke.json"
        evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        result["evidence_json"] = str(evidence_json)
        return result
    finally:
        stop_dashboard_process(process)



def run_cli_json(args: list[str]) -> dict:
    result = subprocess.run(
        [sys.executable, str(ROOT / "social_pack" / "cli.py"), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def phase_16_batch_handoff_dashboard_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    batch_id = "dashboard-phase16-batch-handoff-001"
    campaign_ids = ["dashboard-phase16-batch-a-001", "dashboard-phase16-batch-b-001"]
    for campaign_id in campaign_ids:
        clean_smoke_outputs(campaign_id)
    batch_file = ROOT / "outputs" / f"{batch_id}.json"
    batch_dir = ROOT / "outputs" / "_batches" / batch_id
    if batch_file.exists():
        batch_file.unlink()
    if batch_dir.exists():
        shutil.rmtree(batch_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    campaign_paths: list[str] = []
    for index, campaign_id in enumerate(campaign_ids):
        campaign_path = ROOT / "outputs" / f"{campaign_id}.campaign.json"
        run_cli_json([
            "new-campaign",
            "--campaign-id",
            campaign_id,
            "--brand-name",
            "Dashboard Phase 16 Batch Brand",
            "--topic",
            f"Batch handoff dashboard smoke {index + 1}",
            "--preset",
            "travel_tourism" if index == 0 else "food_beverage",
            "--platforms",
            "ig-carousel,x-thread",
            "--output",
            str(campaign_path),
            "--force",
        ])
        campaign_paths.append(str(campaign_path))
    batch_file.write_text(json.dumps({
        "schema_version": "0.1.0",
        "batch_id": batch_id,
        "campaigns": [{"campaign_path": path} for path in campaign_paths],
    }, indent=2) + "\n", encoding="utf-8")

    base_url = f"http://127.0.0.1:{port}/"
    process = start_dashboard_process(port)
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1500, "height": 1250})
            page.goto(base_url)
            page.evaluate("(payload) => { document.querySelector('input[name=\"output_root\"]').value = payload.output_root; }", {"output_root": "outputs"})
            page.click('[data-nav="handoff"]')
            page.fill('input[name="batch_path"]', str(batch_file.relative_to(ROOT)))
            page.fill('input[name="batch_id"]', batch_id)
            page.click("#generateBatch")
            page.wait_for_function("document.querySelector('#batchResult').textContent.includes('handoff_ready')")
            page.click("#refreshBatchStatus")
            page.wait_for_function("document.querySelector('#batchResult').textContent.includes('local_batch_handoff_only')")
            screenshot_path = evidence_dir / "phase16-batch-handoff-dashboard-smoke.png"
            page.screenshot(path=str(screenshot_path), full_page=True)
            batch_text = page.locator("#batchResult").inner_text()
            browser.close()

        report_path = ROOT / "outputs" / "_batches" / batch_id / "batch-handoff-summary.json"
        status_report_path = ROOT / "outputs" / "_batches" / batch_id / "batch-summary.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        zip_paths = [ROOT / item["zip_path"] for item in report.get("items", []) if item.get("zip_path")]
        result = {
            "ok": True,
            "phase": "Phase 16 batch handoff dashboard smoke",
            "base_url": base_url,
            "health": health,
            "batch_id": batch_id,
            "batch_file": str(batch_file),
            "batch_file_sha256": sha256_file(batch_file),
            "batch_summary": str(report_path),
            "batch_summary_sha256": sha256_file(report_path),
            "dashboard_status_summary": str(status_report_path),
            "dashboard_status_summary_sha256": sha256_file(status_report_path),
            "screenshot": str(screenshot_path),
            "screenshot_sha256": sha256_file(screenshot_path),
            "summary": report.get("summary"),
            "pipeline": report.get("pipeline"),
            "execution_policy": report.get("execution_policy"),
            "zip_count": len(zip_paths),
            "zip_sha256": {path.name: sha256_file(path) for path in zip_paths},
            "batch_handoff_ready_visible": "handoff_ready" in batch_text,
            "local_batch_handoff_visible": "local_batch_handoff_only" in batch_text,
            "non_actions": NON_ACTIONS,
        }
        evidence_json = evidence_dir / "phase16-batch-handoff-dashboard-smoke.json"
        evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        result["evidence_json"] = str(evidence_json)
        return result
    finally:
        stop_dashboard_process(process)


def phase_27_cleanup_dashboard_smoke(port: int, evidence_dir: Path) -> dict:
    from playwright.sync_api import sync_playwright as async_playwright

    campaign_id = "dashboard-phase27-cleanup-001"
    cleanup_root = ROOT / "outputs" / "dashboard-phase27-cleanup-root"
    if cleanup_root.exists():
        shutil.rmtree(cleanup_root)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    pack_dir = cleanup_root / "dashboard-phase27-cleanup-pack"
    pack_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = pack_dir / "manifest.json"
    manifest_path.write_text(json.dumps({"campaign_id": campaign_id}, indent=2) + "\n", encoding="utf-8")
    archive_path = cleanup_root / "dashboard-phase27-cleanup-pack.zip"
    archive_path.write_bytes(b"dashboard-phase27-cleanup-archive")
    make_old(manifest_path)
    make_old(pack_dir)
    make_old(archive_path)

    cleanup_evidence_path = cleanup_root / "_cleanup" / "phase27-cleanup-evidence.json"
    base_url = f"http://127.0.0.1:{port}/"
    process = start_dashboard_process(port)
    try:
        health = wait_for_health(base_url)
        with async_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1500, "height": 1250})
            page.goto(base_url)
            page.click('[data-nav="handoff"]')
            page.fill('input[name="maintenance_output_root"]', str(cleanup_root))
            page.fill('input[name="maintenance_max_age_days"]', '30')
            page.click('#refreshOutputsMaintenance')
            page.wait_for_function("document.querySelector('#outputsMaintenanceResult').textContent.includes('candidate-001')")
            maintenance_summary = json.loads(page.locator('#outputsMaintenanceResult').inner_text())
            maintenance_payload = page.evaluate("""
                async (outputRoot) => {
                  const response = await fetch(`/api/maintenance/outputs?output_root=${encodeURIComponent(outputRoot)}&max_age_days=30`, { cache: 'no-store' });
                  return await response.json();
                }
            """, str(cleanup_root))
            archive_candidate = next(item for item in maintenance_payload['cleanup_candidates'] if item['type'] == 'archive')
            page.fill('input[name="cleanup_candidate_ids"]', archive_candidate['candidate_id'])
            page.fill('input[name="cleanup_evidence_output"]', str(cleanup_evidence_path))
            page.click('#applyOutputsCleanup')
            page.wait_for_function("document.querySelector('#outputsMaintenanceResult').textContent.includes('phase27-cleanup-evidence.json')")
            result_payload = json.loads(page.locator('#outputsMaintenanceResult').inner_text())
            screenshot_path = evidence_dir / 'phase27-cleanup-dashboard-smoke.png'
            page.screenshot(path=str(screenshot_path), full_page=True)
            browser.close()

        result = {
            'ok': True,
            'phase': 'Phase 27 cleanup apply dashboard smoke',
            'base_url': base_url,
            'health': health,
            'campaign_id': campaign_id,
            'cleanup_root': str(cleanup_root),
            'maintenance_report_endpoint': '/api/maintenance/outputs',
            'maintenance_apply_endpoint': '/api/maintenance/outputs/apply',
            'screenshot': str(screenshot_path),
            'screenshot_sha256': sha256_file(screenshot_path),
            'cleanup_evidence': str(cleanup_evidence_path),
            'cleanup_evidence_sha256': sha256_file(cleanup_evidence_path),
            'cleanup_candidates_visible': maintenance_summary.get('cleanup_candidates', 0) >= 1,
            'deleted_items_visible': result_payload.get('deleted_items', 0) >= 1,
            'archive_deleted': not archive_path.exists(),
            'pack_preserved': pack_dir.exists(),
            'manifest_non_actions': result_payload.get('non_actions', []),
            'non_actions': NON_ACTIONS,
        }
        evidence_json = evidence_dir / 'phase27-cleanup-dashboard-smoke.json'
        evidence_json.write_text(json.dumps(result, indent=2, sort_keys=True), encoding='utf-8')
        result['evidence_json'] = str(evidence_json)
        return result
    finally:
        stop_dashboard_process(process)

def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 5D, Phase 11, Phase 14, Phase 16, or Phase 27 localhost dashboard browser smoke.")
    parser.add_argument("--phase", choices=["5d", "11", "14", "16", "27"], default="5d")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--evidence-dir", default="outputs/dashboard-browser-smoke")
    args = parser.parse_args()
    evidence_dir = ROOT / args.evidence_dir
    if args.phase == "27":
        result = phase_27_cleanup_dashboard_smoke(args.port, evidence_dir)
    elif args.phase == "16":
        result = phase_16_batch_handoff_dashboard_smoke(args.port, evidence_dir)
    elif args.phase == "14":
        result = phase_14_reference_lock_dashboard_smoke(args.port, evidence_dir)
    elif args.phase == "11":
        result = phase_11_full_dashboard_handoff_smoke(args.port, evidence_dir)
    else:
        result = phase_5d_browser_smoke(args.port, evidence_dir)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
