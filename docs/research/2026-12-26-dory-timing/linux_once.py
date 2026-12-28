"""One local timing request using the pinned Linux CUDA build in Docker."""
import argparse
import hashlib
from http.server import HTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import urllib.request
import uuid

from test_once import AMP_SHA, DORY_SHA, Proxy, digest, ready, sample_gpu, sha, write
import process_guard

IMAGE = 'sha256:64803d463102a98108aa55a0becf3097eea5a40fbf035dbba268ffdd9174d7b0'
SERVER_SHA = '45b0a638a6af9285529da361e2c53600b876a48b3035f609f686dccc78f7c980'
BUILD = Path('D:/amp-dory-timing-20261226')


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True, encoding='utf8', errors='replace',
                                   stderr=subprocess.STDOUT if args[0] == 'logs' else None).strip()


def inspect_owned(cid, owner):
    obj = json.loads(docker('inspect', cid))[0]
    if (obj['Id'] != cid or obj['Image'] != IMAGE or not obj['State']['Running']
            or obj['Config']['Labels'].get('amp.timing-owner') != owner
            or not obj['HostConfig']['DeviceRequests']
            or obj['HostConfig']['PortBindings'].get('18080/tcp') !=
            [{'HostIp': '127.0.0.1', 'HostPort': '18080'}]):
        raise ValueError('owned container identity mismatch')
    return obj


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
    amp = root / 'amp-timing-build/target/debug/amp.exe'
    packet_path = root / 'study-run-002/django__django-11749-amp/request-0.json'
    packet = json.loads(packet_path.read_text(encoding='utf8'))
    if sha(model) != DORY_SHA or sha(amp) != AMP_SHA or sha(BUILD / 'build/bin/llama-server') != SERVER_SHA:
        raise ValueError('artifact identity mismatch')
    if process_guard.listener_pids(18080) or process_guard.listener_pids(11435):
        raise ValueError('research port occupied')
    args = [str(amp), '--request', str(packet_path), '--model', 'dory2:bf16',
            '--effort', 'high', '--prompt-tokens', '2304', '--timeout-ms', '1200000']
    v = subprocess.run([args[0], 'validate', *args[1:], '--review'], check=True,
                       capture_output=True, text=True, encoding='utf8', timeout=30)
    review = json.loads(v.stdout)['review_sha256']
    out.mkdir(parents=True, exist_ok=False)
    hashes = {f.name: sha(f) for f in (BUILD / 'build/bin').iterdir() if f.is_file() and f.stat().st_size}
    write(out / 'runtime-manifest.json', {'image': IMAGE, 'files': hashes, 'model_sha256': DORY_SHA,
                                          'amp_sha256': AMP_SHA, 'packet_sha256': digest(packet)})
    owner = uuid.uuid4().hex
    cid = proxy = thread = telemetry = None
    stop = threading.Event()
    try:
        cid = docker('run', '-d', '--rm', '--name', 'amp-dory-timing-' + owner,
            '--label', 'amp.timing-owner=' + owner, '--gpus', 'all',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
            '--publish', '127.0.0.1:18080:18080',
            '--mount', f'type=bind,source={BUILD},target=/out,readonly',
            '--mount', f'type=bind,source={model},target=/model/official.gguf,readonly',
            '--env', 'LD_LIBRARY_PATH=/out/build/bin:/usr/local/cuda/lib64',
            '--entrypoint', '/out/build/bin/llama-server', IMAGE,
            '-m', '/model/official.gguf', '--host', '0.0.0.0', '--port', '18080',
            '-c', '16384', '-np', '1', '-ngl', '99', '--jinja', '-lv', '4',
            '--flash-attn', 'on', '--override-kv',
            'dory2.num_loops=int:4,dory2.recurrent_kv_cache_mode=str:per_loop')
        inspect_owned(cid, owner)
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            inspect_owned(cid, owner)
            log = docker('logs', cid)
            if ready(log):
                try:
                    with urllib.request.urlopen('http://127.0.0.1:18080/health', timeout=3) as r:
                        if r.status == 200:
                            break
                except OSError:
                    pass
            time.sleep(2)
        else:
            raise ValueError('GPU readiness timeout')
        (out / 'startup-evidence.log').write_text(log, encoding='utf8')
        proxy = HTTPServer(('127.0.0.1', 11435), Proxy)
        proxy.verify_live = lambda: inspect_owned(cid, owner)
        proxy.model = proxy.served_model = '/model/official.gguf'
        proxy.out, proxy.packet_sha, proxy.attempted = out, digest(packet), False
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        telemetry = threading.Thread(target=sample_gpu, args=(out, stop), daemon=True)
        telemetry.start()
        print('Linux GPU ready; starting one bounded request', flush=True)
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
        if cid:
            try:
                (out / 'server-live.log').write_text(docker('logs', cid), encoding='utf8')
                inspect_owned(cid, owner)
                docker('stop', '--timeout', '20', cid)
                write(out / 'cleanup.json', {'owned_container_stopped': True, 'container': cid})
            except (ValueError, subprocess.CalledProcessError) as exc:
                write(out / 'cleanup.json', {'owned_container_stopped': False, 'error': type(exc).__name__, 'container': cid})


if __name__ == '__main__':
    main()
