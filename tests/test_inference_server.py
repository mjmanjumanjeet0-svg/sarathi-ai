"""Contract tests for the loopback-only local inference HTTP interface."""
from __future__ import annotations

import json
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE))
import inference_server


class InferenceServerTests(unittest.TestCase):
    def setUp(self):
        self.runtime = {
            "checkpoint": {"step": 12, "config": {"max_seq_len": 16}},
            "model": object(),
            "tokenizer": None,
            "stoi": {"<unk>": 0, "नमस्ते": 1},
            "vocab": ["<unk>", "नमस्ते", "भारत"],
            "device": "cpu",
        }
        self.original_generate = inference_server.generate
        inference_server.generate = lambda *args: [2]
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), inference_server.make_handler(self.runtime)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        inference_server.generate = self.original_generate

    def request(self, path, payload=None, content_type="application/json"):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            self.base + path, data=data,
            headers={"Content-Type": content_type} if data is not None else {},
        )
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as exc:
            response = exc
        return response.status, json.loads(response.read().decode("utf-8"))

    def test_health_reports_loaded_checkpoint_without_exposing_path(self):
        status, body = self.request("/health")
        self.assertEqual(status, 200)
        self.assertTrue(body["model_loaded"])
        self.assertEqual(body["checkpoint_step"], 12)
        self.assertNotIn("checkpoint_path", body)

    def test_generate_returns_text_and_raw_continuation_warning(self):
        status, body = self.request("/generate", {"prompt": "नमस्ते"})
        self.assertEqual(status, 200)
        self.assertEqual(body["text"], "भारत")
        self.assertEqual(body["generated_tokens"], 1)
        self.assertIn("not an instruction-tuned assistant", body["warning"])

    def test_invalid_empty_prompt_is_rejected(self):
        status, body = self.request("/generate", {"prompt": "  "})
        self.assertEqual(status, 400)
        self.assertIn("prompt", body["error"])

    def test_prompt_larger_than_checkpoint_context_is_rejected(self):
        prompt = " ".join(["नमस्ते"] * 17)
        status, body = self.request("/generate", {"prompt": prompt})
        self.assertEqual(status, 400)
        self.assertIn("context window", body["error"])

    def test_non_json_content_type_is_rejected(self):
        status, body = self.request("/generate", {"prompt": "नमस्ते"},
                                    content_type="text/plain")
        self.assertEqual(status, 415)
        self.assertEqual(body["error"], "content_type_must_be_application_json")

    def test_request_limits_and_types_are_enforced(self):
        for payload in (
            {"prompt": "नमस्ते", "max_new_tokens": 129},
            {"prompt": "नमस्ते", "max_new_tokens": True},
            {"prompt": "नमस्ते", "temperature": 0},
            {"prompt": "नमस्ते", "top_k": -1},
        ):
            with self.subTest(payload=payload):
                status, _ = self.request("/generate", payload)
                self.assertEqual(status, 400)

    def test_runtime_failure_does_not_leak_internal_exception(self):
        def fail_generation(*args):
            raise RuntimeError("private model internals")
        inference_server.generate = fail_generation
        status, body = self.request("/generate", {"prompt": "नमस्ते"})
        self.assertEqual(status, 500)
        self.assertEqual(body, {"error": "generation_failed"})
        self.assertNotIn("private model internals", json.dumps(body))

    def test_malformed_json_is_rejected_without_traceback_details(self):
        request = Request(
            self.base + "/generate", data=b"{bad json",
            headers={"Content-Type": "application/json"},
        )
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as exc:
            response = exc
        self.assertEqual(response.status, 400)
        self.assertEqual(json.loads(response.read()), {"error": "invalid_json_or_utf8"})

    def test_unknown_route_returns_not_found(self):
        status, body = self.request("/unknown")
        self.assertEqual(status, 404)
        self.assertEqual(body, {"error": "not_found"})

    def test_unexpected_runtime_failure_is_sanitized(self):
        def fail_generation(*args):
            raise OSError("private runtime detail")
        inference_server.generate = fail_generation
        status, body = self.request("/generate", {"prompt": "नमस्ते"})
        self.assertEqual(status, 500)
        self.assertEqual(body, {"error": "generation_failed"})
        self.assertNotIn("private runtime detail", json.dumps(body))

    def test_server_refuses_non_loopback_binding(self):
        with self.assertRaisesRegex(ValueError, "127.0.0.1"):
            inference_server.create_server(Path("unused.pt"), host="0.0.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
