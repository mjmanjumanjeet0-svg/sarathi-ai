"""Loopback-only JSON inference API for a trusted local Sarathi checkpoint.

This is a local integration harness, not a public production service. It exposes
raw next-token continuation only and must not be bound to a public interface.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import torch

from inference_chat import generate, load_assets
from tokenizer import decode, encode


MAX_BODY_BYTES = 16 * 1024
MAX_PROMPT_CHARS = 4000
MAX_NEW_TOKENS = 128


def parse_generation_request(payload: object) -> tuple[str, int, float, int]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise ValueError(f"prompt cannot exceed {MAX_PROMPT_CHARS} characters.")
    count = payload.get("max_new_tokens", 64)
    temperature = payload.get("temperature", 0.9)
    top_k = payload.get("top_k", 40)
    if type(count) is not int or not 1 <= count <= MAX_NEW_TOKENS:
        raise ValueError(f"max_new_tokens must be an integer from 1 to {MAX_NEW_TOKENS}.")
    if type(temperature) not in (int, float) or not 0.1 <= temperature <= 2.0:
        raise ValueError("temperature must be a number from 0.1 to 2.0.")
    if type(top_k) is not int or not 0 <= top_k <= 1000:
        raise ValueError("top_k must be an integer from 0 to 1000.")
    return prompt, count, float(temperature), top_k


def make_handler(runtime: dict):
    lock = threading.Lock()

    class SarathiHandler(BaseHTTPRequestHandler):
        server_version = "SarathiLocalInference/0.1"

        def _send_json(self, status: int, value: dict) -> None:
            raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format: str, *args) -> None:
            # Avoid logging prompts or generated user text.
            return

        def do_GET(self) -> None:
            if self.path != "/health":
                self._send_json(404, {"error": "not_found"})
                return
            self._send_json(200, {
                "status": "ok",
                "model_loaded": True,
                "checkpoint_step": runtime["checkpoint"].get("step", "unknown"),
                "mode": "raw_next_token_continuation",
            })

        def do_POST(self) -> None:
            if self.path != "/generate":
                self._send_json(404, {"error": "not_found"})
                return
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                self._send_json(415, {"error": "content_type_must_be_application_json"})
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_json(400, {"error": "invalid_content_length"})
                return
            if length < 1 or length > MAX_BODY_BYTES:
                self._send_json(413, {"error": "request_body_too_large_or_empty"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                prompt, count, temperature, top_k = parse_generation_request(payload)
                if runtime["tokenizer"] is not None:
                    prompt_ids = runtime["tokenizer"].encode(prompt)
                    decode_output = runtime["tokenizer"].decode
                else:
                    prompt_ids = encode(prompt, runtime["stoi"])
                    decode_output = lambda ids: decode(ids, runtime["vocab"])
                context_limit = runtime["checkpoint"]["config"].get("max_seq_len")
                if (type(context_limit) is not int or context_limit < 1
                        or len(prompt_ids) > context_limit):
                    raise ValueError("prompt exceeds the checkpoint context window.")
                with lock:
                    output_ids = generate(
                        runtime["model"], prompt_ids, runtime["checkpoint"]["config"],
                        count, temperature, top_k, runtime["device"],
                    )
                self._send_json(200, {
                    "text": decode_output(output_ids),
                    "generated_tokens": len(output_ids),
                    "mode": "raw_next_token_continuation",
                    "warning": "This baseline is not an instruction-tuned assistant; output quality depends on a genuinely trained checkpoint.",
                })
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"error": "invalid_json_or_utf8"})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except Exception:
                # Keep unexpected model/runtime details out of HTTP responses.
                self._send_json(500, {"error": "generation_failed"})

    return SarathiHandler


def create_server(checkpoint_path: Path, host: str = "127.0.0.1",
                  port: int = 8765, device_name: str = "cpu") -> ThreadingHTTPServer:
    if host != "127.0.0.1":
        raise ValueError("The local inference server may bind only to 127.0.0.1.")
    if not 0 <= port <= 65535:
        raise ValueError("port must be between 0 and 65535.")
    if device_name not in {"cpu", "cuda"}:
        raise ValueError("device must be cpu or cuda.")
    if device_name == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested but is unavailable.")
    device = torch.device(device_name)
    checkpoint, model, tokenizer, stoi, vocab = load_assets(checkpoint_path, device)
    runtime = {
        "checkpoint": checkpoint, "model": model, "tokenizer": tokenizer,
        "stoi": stoi, "vocab": vocab, "device": device,
    }
    return ThreadingHTTPServer((host, port), make_handler(runtime))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--host", choices=("127.0.0.1",), default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    try:
        server = create_server(Path(args.checkpoint), args.host, args.port, args.device)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(f"Sarathi local inference API listening at http://{args.host}:{server.server_port}")
    print("Local-only raw text continuation; press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
