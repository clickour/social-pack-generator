from __future__ import annotations

import base64
import json
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from social_pack.effect_image_bridge import build_default_comfyui_workflow, render_mock_effect_image

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "tools" / "generate_effect_image.py"

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO0p2L8AAAAASUVORK5CYII="
)


def make_handoff(tmp_path: Path, *, platform: str = "instagram_carousel", width: int = 1080, height: int = 1350) -> Path:
    handoff = {
        "schema_version": "0.1.0",
        "handoff_kind": "image_prompt_handoff",
        "campaign_id": "bridge-test-001",
        "platform": platform,
        "image_api_payload": {
            "prompt": f"Draw a premium effect image for {platform}",
            "negative_prompt": "no blur padding",
            "alt_text": f"Alt text for {platform}",
            "must_show": ["clear focal subject"],
            "must_avoid": ["distorted typography"],
            "source_metadata": {"visual_style": "hand_painted_travel_editorial"},
        },
        "source_packet": {
            "platform": platform,
            "canvas": {"width": width, "height": height, "format": "png"},
        },
    }
    path = tmp_path / f"{platform}.handoff.json"
    path.write_text(json.dumps(handoff), encoding="utf-8")
    return path


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def test_render_mock_effect_image_writes_png_matching_handoff_canvas(tmp_path: Path) -> None:
    handoff_path = make_handoff(tmp_path, width=1600, height=900, platform="x_thread")
    output_path = tmp_path / "x-thread.png"

    render_mock_effect_image(handoff_path, output_path)

    assert output_path.exists()
    assert png_size(output_path) == (1600, 900)


def test_build_default_comfyui_workflow_uses_handoff_prompt_negative_and_canvas(tmp_path: Path) -> None:
    handoff_path = make_handoff(tmp_path, width=1080, height=1920, platform="instagram_story")
    handoff = json.loads(handoff_path.read_text(encoding="utf-8"))

    workflow = build_default_comfyui_workflow(handoff, checkpoint="sdxl.safetensors")

    assert workflow["4"]["class_type"] == "CheckpointLoaderSimple"
    assert workflow["4"]["inputs"]["ckpt_name"] == "sdxl.safetensors"
    assert workflow["5"]["inputs"]["width"] == 1080
    assert workflow["5"]["inputs"]["height"] == 1920
    assert workflow["6"]["inputs"]["text"] == handoff["image_api_payload"]["prompt"]
    assert workflow["7"]["inputs"]["text"] == handoff["image_api_payload"]["negative_prompt"]


class _ComfyHandler(BaseHTTPRequestHandler):
    prompt_payload: dict[str, object] | None = None

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/prompt":
            self.send_error(404)
            return
        length = int(self.headers.get("content-length", "0"))
        raw = self.rfile.read(length)
        payload = json.loads(raw.decode("utf-8"))
        type(self).prompt_payload = payload
        body = json.dumps({"prompt_id": "prompt-123"}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/history/prompt-123":
            body = json.dumps(
                {
                    "prompt-123": {
                        "outputs": {
                            "9": {
                                "images": [
                                    {"filename": "comfy-output.png", "subfolder": "", "type": "output"}
                                ]
                            }
                        }
                    }
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/view":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(PNG_1X1)))
            self.end_headers()
            self.wfile.write(PNG_1X1)
            return
        self.send_error(404)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return


def test_bridge_script_comfyui_provider_posts_workflow_and_downloads_png(tmp_path: Path) -> None:
    handoff_path = make_handoff(tmp_path)
    output_path = tmp_path / "comfyui-output.png"

    server = ThreadingHTTPServer(("127.0.0.1", 0), _ComfyHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(BRIDGE),
                "--handoff",
                str(handoff_path),
                "--output",
                str(output_path),
                "--provider",
                "comfyui",
                "--comfyui-endpoint",
                f"http://127.0.0.1:{server.server_port}",
                "--checkpoint",
                "sdxl.safetensors",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True
    assert payload["provider"] == "comfyui"
    assert payload["output_path"] == str(output_path)
    assert output_path.exists()
    assert output_path.read_bytes() == PNG_1X1
    prompt_payload = _ComfyHandler.prompt_payload
    assert isinstance(prompt_payload, dict)
    workflow = prompt_payload["prompt"]
    assert workflow["4"]["inputs"]["ckpt_name"] == "sdxl.safetensors"
    assert workflow["6"]["inputs"]["text"] == "Draw a premium effect image for instagram_carousel"
    assert workflow["7"]["inputs"]["text"] == "no blur padding"
