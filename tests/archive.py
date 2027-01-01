"""Offline integrity and pilot totals. Run from the repository root."""
import csv
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # Also support python -I.
from skill_guides import valid_anchor

root = Path('docs/research/2026-12-19-initial-pilot')
manifest = root / 'SHA256SUMS'
entries = {}
for line in manifest.read_text().splitlines():
    digest, name = line.split('  ', 1)
    assert name not in entries and '..' not in name and not name.startswith('/')
    entries[name] = digest
actual = {}
for file in root.rglob('*'):
    assert not file.is_symlink()
    if file.is_file() and file != manifest:
        name = file.relative_to(root).as_posix()
        assert re.fullmatch(r'(?:[A-Z]+\.md|results\.csv|receipts/\w+\.json|fixtures/(?:audio/\w+\.wav|visual/\w+\.png|keys/(?:key|code)\.txt)|scripts/\w+\.py\.txt)', name), name
        actual[name] = hashlib.sha256(file.read_bytes()).hexdigest()
assert actual == entries
assert [len(list(root.rglob('*.'+ext))) for ext in ('json','png','wav')] == [53,9,17]

def valid(r):
    fields = set('id question image effort model first_ms status ms'.split())
    fields.update('answer served input output reasoning'.split() if r['status']=='ok' else ['error'])
    return set(r)==fields

records = {}
for file in (root/'receipts').glob('*.json'):
    r = json.loads(file.read_text(encoding='utf8'))
    assert valid(r) and not valid(dict(r, forbidden=True))
    assert file.stem == r['id']
    records[file.stem] = r
with (root/'results.csv').open(encoding='utf8',newline='') as stream:
    rows = list(csv.DictReader(stream))
assert len(rows)==53 and {r['id'] for r in rows}==set(records)
for row in rows:
    r = records[row['id']]
    for k in 'id status model effort first_ms elapsed_ms input output reasoning answer'.split():
        val = r.get('ms' if k=='elapsed_ms' else k)
        assert row[k]==('' if val is None else str(val)), (r['id'],k)
ok = [r for r in records.values() if r['status']=='ok']
assert set(records)-{r['id'] for r in ok}=={'AUprobe','AU3','AUurl'}
totals = [sum(r[k] for r in ok) for k in ('input','output','reasoning')]
median = statistics.median(r['ms'] for r in ok)
assert totals==[16962,1287,345] and median==2046
for md in [*Path('.').glob('*.md'),*Path('docs').rglob('*.md')]:
    for link in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
        if re.fullmatch(r'codex://threads/[A-Za-z0-9_-]+', link):
            continue
        if link.startswith('https://'):
            continue
        filename, _, anchor = link.partition("#")
        target = md.parent / filename if filename else md
        if anchor:
            assert valid_anchor(target.read_text(encoding="utf8"), anchor), (md, link)
        # Frozen skill text preserves the original link, with the entry renamed
        # outside host discovery. Verify that the archived entry really exists.
        field = Path('docs/research/2026-12-20-field')
        if link == '../SKILL.md' and md.parent in (
            field/'snapshot/skill/references', field/'candidate/references'
        ):
            target = md.parent.parent/'entry.md'
            assert target.read_text(encoding='utf8').startswith('---\nname: amp\n')
        assert target.exists(), (md,link)
print('Archive verified. 53 records, 52 dispatches, 50 completions.')
if '--summary' in sys.argv:
    print('Input, output, included reasoning:',totals,'Median ms:',median)
