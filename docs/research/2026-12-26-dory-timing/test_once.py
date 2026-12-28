"""One local AMP request, with GPU telemetry and server timing evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '2026-12-27-swebench-ablation'))
import process_guard
from protocol import DORY_SHA, digest
from start_owned import ready, sha
from transport import AMP_SYSTEM, ROUTE, payload

SERVER_SHA = '656190d34686a9ba10ba03f782c8b85fcd1b96759f9a52be7e66dc1b80682edf'
AMP_SHA = '6b90a5b12ac0357ff2d222b3987e569934c009f3be6e0ee3d75d5aaad82d1272'


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf8')


class Proxy(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        try:
            if self.path != '/api/chat' or self.server.attempted:
                raise ValueError('duplicate or invalid route')
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 262144:
                raise ValueError('request size')
            req = json.loads(self.rfile.read(length))
            messages = req['messages']
            if (req['model'] != 'dory2:bf16' or len(messages) != 2
                    or messages[0] != {'role': 'system', 'content': AMP_SYSTEM}
                    or messages[1]['role'] != 'user'
                    or digest(json.loads(messages[1]['content'])) != self.server.packet_sha):
                raise ValueError('request identity')
            self.server.verify_live()
            self.server.attempted = True
            write(self.server.out / 'dispatch.json', {'attempts': 1, 'utc': datetime.now(timezone.utc).isoformat()})
            body = json.dumps(payload(messages, self.server.model)).encode()
            upstream = urllib.request.Request(ROUTE, body, {'Content-Type': 'application/json'})
            start = time.perf_counter()
            with urllib.request.urlopen(upstream, timeout=1180) as response:
                data = json.load(response)
            elapsed = time.perf_counter() - start
            if data['model'] != self.server.served_model:
                raise ValueError('served model mismatch')
            choice = data['choices'][0]
            write(self.server.out / 'server-timings.json', {
                'wall_seconds': elapsed, 'timings': data.get('timings'),
                'usage': data.get('usage'), 'finish_reason': choice.get('finish_reason'),
                'content_chars': len(choice['message'].get('content') or '')})
            reply = json.dumps({'model': 'dory2:bf16', 'done': True,
                                'message': {'role': 'assistant', 'content': choice['message'].get('content') or ''}}).encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            write(self.server.out / 'proxy-error.json', {'error_type': type(exc).__name__})
            self.send_error(502, type(exc).__name__)


def sample_gpu(out, stop):
    with (out / 'gpu.csv').open('x', encoding='utf8') as f:
        while not stop.is_set():
            try:
                r = subprocess.run(['nvidia-smi', '--query-gpu=timestamp,name,utilization.gpu,utilization.memory,memory.used,power.draw',
                                    '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10)
                f.write(r.stdout if r.returncode == 0 else 'telemetry unavailable\n')
                f.flush()
            except (OSError, subprocess.TimeoutExpired):
                f.write('telemetry unavailable\n')
                f.flush()
            stop.wait(5)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('root', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    if not a.execute:
        p.error('explicit --execute required')
    root, out = a.root.resolve(), a.output.resolve()
    model = root / 'dory-official-artifact/official.gguf'
    server = root / 'llama-build-cuda-v2/bin/llama-server.exe'
    amp = root / 'amp-timing-build/target/debug/amp.exe'
    packet_path = root / 'study-run-002/django__django-11749-amp/request-0.json'
    packet = json.loads(packet_path.read_text(encoding='utf8'))
    if sha(model) != DORY_SHA or sha(server) != SERVER_SHA or sha(amp) != AMP_SHA:
        raise ValueError('artifact identity mismatch')
    if process_guard.listener_pids(18080) or process_guard.listener_pids(11435):
        raise ValueError('research port occupied')
    args = [str(amp), '--request', str(packet_path), '--model', 'dory2:bf16',
            '--effort', 'high', '--prompt-tokens', '2304', '--timeout-ms', '1200000']
    validation = subprocess.run([args[0], 'validate', *args[1:], '--review'], check=True,
                                capture_output=True, text=True, encoding='utf8', timeout=30)
    review = json.loads(validation.stdout)['review_sha256']
    out.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, 'PATH': str(root / 'cuda-py/nvidia/cu13/bin/x86_64') + os.pathsep + os.environ['PATH']}
    command = [str(server), '-m', str(model), '--host', '127.0.0.1', '--port', '18080',
               '-c', '16384', '-np', '1', '-ngl', '99', '--jinja', '-lv', '4', '--flash-attn', 'on',
               '--override-kv', 'dory2.num_loops=int:4,dory2.recurrent_kv_cache_mode=str:per_loop']
    proc = proxy = thread = telemetry = None
    stop = threading.Event()
    try:
        with (out / 'server-live.log').open('xb', buffering=0) as log:
            proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env)
            record = process_guard.process_record(proc.pid)
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise ValueError('server exited')
                text = (out / 'server-live.log').read_text(encoding='utf8', errors='replace')
                if ready(text) and process_guard.listener_pids(18080) == {proc.pid}:
                    break
                time.sleep(2)
            else:
                raise ValueError('GPU readiness timeout')
            snapshot = out / 'startup-evidence.log'
            snapshot.write_text(text, encoding='utf8', newline='\n')
            config = {'server_pid': proc.pid, 'server_created': record['created'],
                      'server_exe': str(server), 'server_sha256': SERVER_SHA, 'model': str(model),
                      'startup_log': str(snapshot), 'startup_sha': sha(snapshot),
                      'owner_script_sha256': sha(Path(__file__))}
            binding = {k: config[k] for k in ('server_pid', 'server_created', 'server_sha256',
                                               'startup_sha', 'owner_script_sha256')}
            config['startup_binding'] = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
            process_guard.check(config, sha)
            write(out / 'config.json', config)
            proxy = HTTPServer(('127.0.0.1', 11435), Proxy)
            proxy.config, proxy.model, proxy.out = config, model, out
            proxy.verify_live = lambda: process_guard.check_live(config)
            proxy.served_model = str(model)
            proxy.packet_sha, proxy.attempted = digest(packet), False
            thread = threading.Thread(target=proxy.serve_forever, daemon=True)
            thread.start()
            telemetry = threading.Thread(target=sample_gpu, args=(out, stop), daemon=True)
            telemetry.start()
            print('GPU ready; starting one bounded request', flush=True)
            start = time.perf_counter()
            result = subprocess.run([args[0], 'run', *args[1:], '--provider', 'ollama',
                                    '--review-sha256', review, '--once', str(out / 'request.once'),
                                    '--no-telemetry'], capture_output=True, text=True, encoding='utf8', timeout=1220)
            response = json.loads(result.stdout)
            receipt = response.get('receipt') or {}
            write(out / 'result.json', {'status': response.get('status'), 'exit_code': result.returncode,
                                       'wall_seconds': time.perf_counter() - start,
                                       'provider': receipt.get('provider'), 'served_model': receipt.get('served_model'),
                                       'dispatch_count': receipt.get('dispatch_count'),
                                       'synthetic': receipt.get('synthetic'), 'upstream_attempted': proxy.attempted})
            print('Request finished:', response.get('status'), flush=True)
    finally:
        stop.set()
        if telemetry:
            telemetry.join(timeout=15)
        if proxy:
            proxy.shutdown()
            proxy.server_close()
        if thread:
            thread.join(timeout=5)
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    main()
