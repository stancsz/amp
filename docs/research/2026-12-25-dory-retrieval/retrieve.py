"""Bounded lexical retrieval over the checked-out, tracked Python source."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import subprocess
import sys

STOP = frozenset("the a an and or of to in on for with is are be as at by from it this that "
                 "not when then if else can will should would have has was were into file "
                 "test tests code using use used also but return returns true false none self".split())


def tokens(text):
    words = re.findall(r"[A-Za-z_][A-Za-z_0-9]*", text)
    out = []
    for word in words:
        split = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", word).replace("_", " ").lower().split()
        for t in set(split + [word.lower()]):
            if len(t) >= 3 and t not in STOP:
                out.append(t)
    return out


def retrieve(root, issue):
    names = subprocess.run(["git", "ls-files", "-z", "--", "*.py"], cwd=root,
        capture_output=True, check=True, timeout=30).stdout.decode("utf8", "replace").split("\0")
    query = set(tokens(issue[:12000]))
    documents, df = [], Counter()
    for name in sorted(set(names)):
        if not name or ".git" in Path(name).parts:
            continue
        path = root / name
        try:
            if not path.resolve().is_relative_to(root.resolve()) or not path.is_file() or path.stat().st_size > 131072:
                continue
            text = path.read_text(encoding="utf8")
        except (OSError, UnicodeError):
            continue
        counts = Counter(tokens(text))
        counts.update(tokens(name) * 3)
        matched = set(counts) & query
        df.update(matched)
        documents.append((name, sum(counts.values()), {t: counts[t] for t in matched}, matched))
    if not documents or not query:
        return []
    n = len(documents)
    avg = sum(d[1] for d in documents) / n or 1
    idf = {t: math.log(1 + (n - count + .5) / (count + .5)) for t, count in df.items()}
    def score(doc):
        _, length, counts, matched = doc
        return sum(idf[t] * counts[t] * 2.2 / (counts[t] + 1.2 * (.25 + .75 * length / avg))
                   for t in sorted(matched))
    ranked = sorted(documents, key=lambda d: (-score(d), d[0]))
    result = []
    for name, _, _, matched in ranked[:3]:
        if not matched:
            continue
        lines = (root / name).read_text(encoding="utf8").splitlines()
        line_scores = [sum(idf.get(t, 0) for t in sorted(set(tokens(line)) & query)) for line in lines]
        starts = range(max(1, len(lines) - 41))
        start = max(starts, key=lambda i: sum(line_scores[i:i+42]))
        snippet = "\n".join(f"{i+1}: {lines[i]}" for i in range(start, min(start+42, len(lines))))[:2800]
        result.append({"path": name, "start": start + 1, "snippet": snippet})
    return result


def augment(issue, results):
    context = json.dumps(results, ensure_ascii=False)
    return {**issue, "problem_statement": issue["problem_statement"] +
            "\nRepository search results from the base checkout:\n" + context}


if __name__ == "__main__":
    print(json.dumps(retrieve(Path("/testbed"), json.load(sys.stdin)["issue"]), ensure_ascii=True))
