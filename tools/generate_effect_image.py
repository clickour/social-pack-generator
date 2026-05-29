#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import TextIO

from social_pack.effect_image_bridge import BridgeError, render_mock_effect_image, run_comfyui_effect_image


def emit(payload: dict[str, object], *, stream: TextIO | None = None) -> None:
    if stream is None:
        stream = sys.stdout
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate one effect image from a social-pack handoff JSON.")
    parser.add_argument("--handoff", default=None, help="Path to {platform}.handoff.json. Defaults to $SOCIAL_PACK_HANDOFF_JSON.")
    parser.add_argument("--output", default=None, help="Path to PNG output. Defaults to $SOCIAL_PACK_OUTPUT_PATH.")
    parser.add_argument("--provider", choices=["mock", "comfyui"], default="mock")
    parser.add_argument("--comfyui-endpoint", default="http://127.0.0.1:8188", help="Local ComfyUI endpoint for provider=comfyui.")
    parser.add_argument("--checkpoint", default="sd_xl_base_1.0.safetensors", help="Checkpoint name injected into the workflow.")
    parser.add_argument("--workflow-json", help="Optional ComfyUI API-format workflow template JSON.")
    parser.add_argument("--timeout", type=float, default=120.0, help="ComfyUI history wait timeout in seconds.")
    parser.add_argument("--poll-interval", type=float, default=0.5, help="ComfyUI history polling interval in seconds.")
    return parser



def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        handoff_env = os.environ.get("SOCIAL_PACK_HANDOFF_JSON", "")
        output_env = os.environ.get("SOCIAL_PACK_OUTPUT_PATH", "")
        handoff_path = Path(args.handoff) if args.handoff else Path(handoff_env)
        output_path = Path(args.output) if args.output else Path(output_env)
        if not str(handoff_path):
            raise BridgeError("missing --handoff and SOCIAL_PACK_HANDOFF_JSON")
        if not str(output_path):
            raise BridgeError("missing --output and SOCIAL_PACK_OUTPUT_PATH")
        if args.provider == "mock":
            final_path = render_mock_effect_image(handoff_path, output_path)
        else:
            workflow_path = Path(args.workflow_json) if args.workflow_json else None
            final_path = run_comfyui_effect_image(
                handoff_path,
                output_path,
                endpoint=args.comfyui_endpoint,
                checkpoint=args.checkpoint,
                workflow_path=workflow_path,
                timeout_seconds=args.timeout,
                poll_interval=args.poll_interval,
            )
        emit(
            {
                "ok": True,
                "provider": args.provider,
                "handoff_path": str(handoff_path),
                "output_path": str(final_path),
                "comfyui_endpoint": args.comfyui_endpoint if args.provider == "comfyui" else None,
                "checkpoint": args.checkpoint if args.provider == "comfyui" else None,
            }
        )
        return 0
    except BridgeError as exc:
        emit({"ok": False, "error": str(exc)}, stream=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
