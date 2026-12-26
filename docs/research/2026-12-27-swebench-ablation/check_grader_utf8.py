"""Exercise the official local dataset loader with a non-ASCII fixture on Windows."""
import json
from pathlib import Path
import sys
import tempfile
import types

resource = types.ModuleType("resource")
resource.RLIMIT_NOFILE = 7
resource.setrlimit = lambda *args: None
sys.modules["resource"] = resource
from swebench.harness.utils import load_swebench_dataset

assert sys.flags.utf8_mode == 1
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "fixture.json"
    expected = [{"instance_id": "fixture", "problem_statement": "é — 東京"}]
    path.write_text(json.dumps(expected, ensure_ascii=False), encoding="utf8")
    assert load_swebench_dataset(str(path)) == expected
print("Official UTF-8 loader fixture passed")
