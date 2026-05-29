from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


class BridgeError(Exception):
    pass


JSONDict = dict[str, Any]


def _round_up_multiple(value: int, multiple: int) -> int:
    if value <= 0:
        raise BridgeError(f"value must be positive for round-up: {value}")
    return ((value + multiple - 1) // multiple) * multiple


def comfyui_generation_canvas_from_handoff(handoff: JSONDict) -> tuple[int, int]:
    width, height = canvas_from_handoff(handoff)
    return _round_up_multiple(width, 8), _round_up_multiple(height, 8)


def _crop_png_to_requested_canvas(output_path: Path, handoff: JSONDict) -> None:
    expected_width, expected_height = canvas_from_handoff(handoff)
    with Image.open(output_path) as image:
        actual_width, actual_height = image.size
        if (actual_width, actual_height) == (expected_width, expected_height):
            return
        if actual_width < expected_width or actual_height < expected_height:
            raise BridgeError(
                "ComfyUI output canvas "
                f"{actual_width}x{actual_height} is smaller than requested {expected_width}x{expected_height}"
            )
        left = max(0, (actual_width - expected_width) // 2)
        top = max(0, (actual_height - expected_height) // 2)
        cropped = image.crop((left, top, left + expected_width, top + expected_height))
        cropped.save(output_path, format="PNG", optimize=True)


def _default_comfyui_seed() -> int:
    return max(1, time.time_ns() % 2_147_483_647)



def load_handoff(path: Path) -> JSONDict:
    if not path.exists() or not path.is_file():
        raise BridgeError(f"handoff JSON does not exist: {path}")
    try:
        handoff = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BridgeError(f"handoff JSON is invalid: {path}: {exc}") from exc
    if handoff.get("handoff_kind") != "image_prompt_handoff":
        raise BridgeError("handoff JSON must be image_prompt_handoff")
    return handoff



def canvas_from_handoff(handoff: JSONDict) -> tuple[int, int]:
    canvas = handoff.get("source_packet", {}).get("canvas", {})
    width = int(canvas.get("width", 0) or 0)
    height = int(canvas.get("height", 0) or 0)
    if width <= 0 or height <= 0:
        raise BridgeError("handoff source_packet.canvas must include positive width and height")
    return width, height



def prompt_payload_from_handoff(handoff: JSONDict) -> JSONDict:
    payload = handoff.get("image_api_payload")
    if not isinstance(payload, dict):
        raise BridgeError("handoff missing image_api_payload")
    return payload



def render_mock_effect_image(handoff_path: Path, output_path: Path) -> Path:
    handoff = load_handoff(handoff_path)
    width, height = canvas_from_handoff(handoff)
    payload = prompt_payload_from_handoff(handoff)
    prompt = str(payload.get("prompt", "Generated effect image"))
    negative = str(payload.get("negative_prompt", ""))
    platform = str(handoff.get("platform", "unknown"))
    campaign_id = str(handoff.get("campaign_id", "campaign"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (width, height), color="#f5ead9")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.load_default()
    body_font = ImageFont.load_default()
    margin = max(24, width // 18)
    draw.rounded_rectangle((margin, margin, width - margin, height - margin), radius=max(16, width // 30), outline="#2f5d50", width=max(4, width // 240), fill="#fffaf1")
    draw.text((margin * 1.2, margin * 1.2), f"{campaign_id} · {platform}", fill="#2f5d50", font=title_font)
    draw.text((margin * 1.2, margin * 2.4), prompt[:220], fill="#1f2a2a", font=body_font)
    if negative:
        draw.text((margin * 1.2, min(height - margin * 2.2, margin * 4.2)), f"negative: {negative[:120]}", fill="#7a4434", font=body_font)
    image.save(output_path, format="PNG", optimize=True)
    return output_path



def build_default_comfyui_workflow(handoff: JSONDict, *, checkpoint: str, seed: int | None = None) -> JSONDict:
    width, height = comfyui_generation_canvas_from_handoff(handoff)
    payload = prompt_payload_from_handoff(handoff)
    workflow_seed = _default_comfyui_seed() if seed is None else seed
    return {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": workflow_seed,
                "steps": 24,
                "cfg": 5,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1,
                "model": ["4", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": str(payload.get("prompt", "")), "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": str(payload.get("negative_prompt", "")), "clip": ["4", 1]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"social-pack-{handoff.get('campaign_id', 'campaign')}", "images": ["8", 0]}},
    }



def _load_workflow_template(workflow_path: Path | None, handoff: JSONDict, checkpoint: str, seed: int) -> JSONDict:
    if workflow_path is None:
        return build_default_comfyui_workflow(handoff, checkpoint=checkpoint, seed=seed)
    try:
        workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BridgeError(f"workflow JSON does not exist: {workflow_path}") from exc
    except json.JSONDecodeError as exc:
        raise BridgeError(f"workflow JSON is invalid: {workflow_path}: {exc}") from exc
    if not isinstance(workflow, dict):
        raise BridgeError("workflow JSON must be a ComfyUI API-format object")
    return inject_handoff_into_workflow(workflow, handoff, checkpoint=checkpoint, seed=seed)



def inject_handoff_into_workflow(workflow: JSONDict, handoff: JSONDict, *, checkpoint: str, seed: int | None = None) -> JSONDict:
    width, height = comfyui_generation_canvas_from_handoff(handoff)
    payload = prompt_payload_from_handoff(handoff)
    prompt = str(payload.get("prompt", ""))
    negative = str(payload.get("negative_prompt", ""))
    workflow_seed = _default_comfyui_seed() if seed is None else seed
    positive_written = False
    negative_written = False
    workflow = json.loads(json.dumps(workflow))
    for node_id in sorted(workflow.keys(), key=str):
        node = workflow[node_id]
        if not isinstance(node, dict):
            continue
        class_type = node.get("class_type")
        inputs = node.setdefault("inputs", {})
        if class_type == "CheckpointLoaderSimple":
            inputs["ckpt_name"] = checkpoint
        elif class_type == "KSampler":
            inputs["seed"] = workflow_seed
        elif class_type == "EmptyLatentImage":
            inputs["width"] = width
            inputs["height"] = height
            inputs.setdefault("batch_size", 1)
        elif class_type == "CLIPTextEncode" and not positive_written:
            inputs["text"] = prompt
            positive_written = True
        elif class_type == "CLIPTextEncode" and not negative_written:
            inputs["text"] = negative
            negative_written = True
        elif class_type == "SaveImage":
            inputs["filename_prefix"] = f"social-pack-{handoff.get('campaign_id', 'campaign')}"
    return workflow



def _json_request(url: str, *, method: str = "GET", payload: JSONDict | None = None) -> JSONDict:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        raw = response.read().decode("utf-8")
    return json.loads(raw) if raw else {}



def _bytes_request(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"Accept": "image/png"}, method="GET")
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
        return response.read()



def _normalize_endpoint(endpoint: str) -> str:
    value = endpoint.strip()
    if not value:
        raise BridgeError("ComfyUI endpoint must not be empty")
    if value.startswith("http://") or value.startswith("https://"):
        return value.rstrip("/")
    return f"http://{value.rstrip('/')}"



def run_comfyui_effect_image(
    handoff_path: Path,
    output_path: Path,
    *,
    endpoint: str,
    checkpoint: str,
    workflow_path: Path | None = None,
    poll_interval: float = 0.5,
    timeout_seconds: float = 120.0,
) -> Path:
    handoff = load_handoff(handoff_path)
    workflow_seed = _default_comfyui_seed()
    workflow = _load_workflow_template(workflow_path, handoff, checkpoint, workflow_seed)
    base = _normalize_endpoint(endpoint)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prompt_response = _json_request(f"{base}/prompt", method="POST", payload={"prompt": workflow})
    prompt_id = prompt_response.get("prompt_id")
    if not prompt_id:
        raise BridgeError(f"ComfyUI /prompt response missing prompt_id: {prompt_response}")

    deadline = time.monotonic() + timeout_seconds
    history_payload: JSONDict | None = None
    while time.monotonic() < deadline:
        history_payload = _json_request(f"{base}/history/{prompt_id}")
        if history_payload.get(prompt_id):
            break
        time.sleep(poll_interval)
    if not history_payload or not history_payload.get(prompt_id):
        raise BridgeError(f"timed out waiting for ComfyUI history for prompt_id={prompt_id}")

    prompt_record = history_payload[prompt_id]
    outputs = prompt_record.get("outputs", {})
    image_meta: JSONDict | None = None
    for node in outputs.values():
        images = node.get("images", []) if isinstance(node, dict) else []
        if images:
            image_meta = images[0]
            break
    if image_meta is None:
        raise BridgeError(f"ComfyUI history did not expose output images for prompt_id={prompt_id}")

    query = urllib.parse.urlencode(
        {
            "filename": image_meta.get("filename", ""),
            "subfolder": image_meta.get("subfolder", ""),
            "type": image_meta.get("type", "output"),
        }
    )
    png_bytes = _bytes_request(f"{base}/view?{query}")
    output_path.write_bytes(png_bytes)
    _crop_png_to_requested_canvas(output_path, handoff)
    return output_path
