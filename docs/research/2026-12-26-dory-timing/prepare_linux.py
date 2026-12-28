"""Copy the pinned runtime source and remove the Windows-only token helper target."""
import argparse
from pathlib import Path
import shutil

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('destination', type=Path)
a = p.parse_args()
shutil.copytree(a.source, a.destination, ignore=shutil.ignore_patterns('.git'))
cmake = a.destination / 'CMakeLists.txt'
lines = cmake.read_text(encoding='utf8').splitlines(keepends=True)
remove = ('add_executable(amp-chat-count ', 'target_link_libraries(amp-chat-count ',
          'target_compile_features(amp-chat-count ')
removed = [line for line in lines if line.startswith(remove)]
if len(removed) != 3:
    raise ValueError('unexpected helper target definition')
cmake.write_text(''.join(line for line in lines if not line.startswith(remove)), encoding='utf8')
