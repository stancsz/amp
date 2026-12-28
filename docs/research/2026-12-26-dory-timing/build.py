"""Create a private AMP build for a single local timing experiment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def main():
    p = argparse.ArgumentParser()
    p.add_argument('previous_build', type=Path)
    p.add_argument('destination', type=Path)
    a = p.parse_args()
    dest = a.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    for name in ('Cargo.toml', 'Cargo.lock'):
        shutil.copy2(a.previous_build / name, dest / name)
    for name in ('src', 'profiles', 'schemas'):
        shutil.copytree(a.previous_build / name, dest / name)
    for name, old, new in (
        ('src/config.rs', 'number!(timeout_ms, "timeout-ms", 120000);',
         'number!(timeout_ms, "timeout-ms", 1200000);'),
        ('src/schemas.rs', '("timeout_ms", 120000)', '("timeout_ms", 1200000)'),
        ('src/help.rs', 'range 1-120000)', 'range 1-1200000)'),
    ):
        path = dest / name
        contents = path.read_text(encoding='utf8')
        if contents.count(old) != 1:
            raise ValueError('unexpected patch target: ' + name)
        path.write_text(contents.replace(old, new), encoding='utf8')
    manifest = {str(f.relative_to(dest)): hashlib.sha256(f.read_bytes()).hexdigest()
                for f in dest.rglob('*') if f.is_file()}
    (dest / 'source-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    subprocess.run(['cargo', '+1.95-x86_64-pc-windows-msvc', 'build', '--offline', '--locked',
                    '--features', 'ollama'], cwd=dest,
                   env={**os.environ, 'CARGO_NET_OFFLINE': 'true'}, check=True)
    exe = dest / 'target/debug/amp.exe'
    print('AMP SHA256', hashlib.sha256(exe.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
