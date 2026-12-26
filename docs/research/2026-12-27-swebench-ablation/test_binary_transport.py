"""Opt-in scoped AMP binary integration against an in-process mock only.

Set AMP_ABLATION_TEST_BINARY to the pinned research binary. No GPU or model is used.
"""
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
import tempfile
import threading
import unittest

import run
import transport
from protocol import digest, normalize_packet


@unittest.skipUnless(os.environ.get("AMP_ABLATION_TEST_BINARY"), "scoped AMP binary not supplied")
class BinaryTransportTests(unittest.TestCase):
    def test_real_amp_and_direct_with_mock_backend(self):
        binary = Path(os.environ["AMP_ABLATION_TEST_BINARY"]).resolve()
        seen = []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "mock-model"

            class Backend(BaseHTTPRequestHandler):
                def do_POST(self):
                    seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                    data = json.dumps({"model": str(model), "choices": [{"finish_reason": "stop",
                        "message": {"content": '{"op":"finish"}'}}]}).encode()
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(data)

                def log_message(self, *_):
                    pass

            backend = HTTPServer(("127.0.0.1", 0), Backend)
            # The actual binary has a fixed loopback port. Binding must fail if occupied.
            proxy = HTTPServer(("127.0.0.1", 11435), transport.Transport)
            proxy.evidence_root, proxy.model_path = root, model
            proxy.startup_sha, proxy.gpu_layers, proxy.seen = "mock", 53, set()
            proxy.check_process = lambda: None
            original = transport.ROUTE
            transport.ROUTE = f"http://127.0.0.1:{backend.server_port}/mock-only"
            threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in (backend, proxy)]
            for thread in threads:
                thread.start()
            try:
                raw = {"schema_version": 1, "operation": "prompt", "goal": "修正 café",
                       "payload": {"task": "Δ test"}}

                def bind(packet, arm, step):
                    context = dict(run="mock", case="fixture", arm=arm, step=step, packet_sha=digest(packet))
                    (root / "context.json").write_text(json.dumps(context), encoding="utf8")

                bind(raw, "amp", 0)
                with self.assertRaises(ValueError):
                    run.invoke("amp", raw, root, 0, binary, root)
                self.assertEqual(len(seen), 0, "rejected packet reached mock backend")
                for step, packet in enumerate((normalize_packet(raw), normalize_packet({**raw,
                        "evidence": ["évidence"], "constraints": ["保留"]})), 1):
                    for arm in ("amp", "direct"):
                        bind(packet, arm, step)
                        self.assertEqual(run.invoke(arm, packet, root, step, binary, root), '{"op":"finish"}')
                    self.assertEqual(json.loads(seen[-2]["messages"][1]["content"]),
                                     json.loads(seen[-1]["messages"][0]["content"]))
                self.assertEqual(len(seen), 4)
            finally:
                for server in (proxy, backend):
                    server.shutdown()
                    server.server_close()
                for thread in threads:
                    thread.join()
                transport.ROUTE = original
