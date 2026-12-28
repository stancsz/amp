"""Fetch hash-verified NVIDIA redistributables into a new private directory."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

BASE = 'https://developer.download.nvidia.com/compute/cuda/redist/'
MANIFEST = 'redistrib_12.9.1.json'
COMPONENTS = ('cuda_nvcc', 'cuda_cudart', 'cuda_cccl', 'libcublas', 'cuda_nvml_dev')


def main():
    root = Path(sys.argv[1]).resolve()
    selected = tuple(sys.argv[2:]) or COMPONENTS
    if not set(selected) <= set(COMPONENTS):
        raise ValueError("unknown component")
    root.mkdir(parents=True, exist_ok=bool(sys.argv[2:]))
    with urllib.request.urlopen(BASE + MANIFEST) as response:
        manifest = json.load(response)
    manifest_path = root / MANIFEST
    if not manifest_path.exists():
        manifest_path.write_text(json.dumps({k: manifest[k] for k in COMPONENTS}, indent=2), encoding='utf-8')

    def download(name):
        entry = manifest[name]['windows-x86_64']
        archive = root / (name + '.zip')
        with urllib.request.urlopen(BASE + entry['relative_path']) as source, archive.open('xb') as dest:
            shutil.copyfileobj(source, dest)
        digest = hashlib.file_digest(archive.open('rb'), 'sha256').hexdigest()
        if digest != entry['sha256']:
            raise ValueError(f'{name} checksum mismatch')
        print(name, 'verified', flush=True)
        return archive

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        archives = list(pool.map(download, selected))
    toolkit = root / 'toolkit'
    toolkit.mkdir(exist_ok=True)
    for archive in archives:
        with zipfile.ZipFile(archive) as source:
            for info in source.infolist():
                parts = Path(info.filename).parts[1:]
                if not parts or info.is_dir() or '..' in parts:
                    continue
                target = toolkit.joinpath(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(info) as inp, target.open('wb') as out:
                    shutil.copyfileobj(inp, out)
    print('Toolkit:', toolkit, flush=True)


if __name__ == '__main__':
    main()
