"""Privacy-preserving summary of delegation and literal command events."""

from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from typing import Any

PHRASES = ("实作职责", "整块授权", "默认委派", "gpt-6-luna")
ROOTS = (
    Path.home() / ".codex" / "sessions",
    Path.home() / ".codex" / "archived_sessions",
)


def find_session(identifier: str) -> Path:
    p = Path(identifier)
    if p.is_file():
        return p
    found = [
        q
        for root in ROOTS
        if root.exists()
        for q in root.rglob(f"*{identifier}*.jsonl")
    ]
    if len(found) != 1:
        raise ValueError("session id must resolve to one local JSONL file")
    return found[0]


def _cmds_from_js(source: str) -> list[str]:
    out = []
    for m in re.finditer(r"tools\.exec_command\s*\(\s*\{", source):
        tail = source[m.end() :]
        q = re.search(r"\bcmd\s*:\s*([`\'\"])", tail)
        if not q:
            out.append("")
            continue
        quote = q.group(1)
        start = m.end() + q.end()
        i = start
        esc = False
        while i < len(source):
            if source[i] == quote and not esc:
                break
            esc = source[i] == "\\" and not esc
            if source[i] != "\\":
                esc = False
            i += 1
        out.append(source[start:i])
    return out


def _cmd_arg(v: Any) -> str | None:
    if isinstance(v, dict):
        return v.get("cmd") if isinstance(v.get("cmd"), str) else None
    if isinstance(v, str):
        try:
            o = json.loads(v)
        except json.JSONDecodeError:
            return None
        if isinstance(o, dict) and isinstance(o.get("cmd"), str):
            return o["cmd"]
    return None


def classify(command: str) -> list[str]:
    c = re.sub(r"\bgit\s+-c\s+(?:'[^']*'|\"[^\"]*\"|\S+)\s+", "git ", command.lower())
    c = re.sub(r"'(?:\\.|[^'])*'|\"(?:\\.|[^\"])*\"", " ", c)
    c = re.sub(r"(?m)#.*$|^\s*rem\b.*$", "", c)
    cats = []
    if re.search(r"\bgit\s+push\b[^;\n]*--dry-run\b", c):
        cats.append("git_push_dry_run")
    if re.search(r"\bgit\s+push\b(?![^;\n]*--dry-run)", c):
        cats.append("git_push")
    if re.search(r"\b(compress-archive|tar\s+-c|npm\s+pack|cargo\s+package)\b", c):
        cats.append("packaging")
    if re.search(r"\bffmpeg\b", c):
        cats.append("media_processing")
    if re.search(
        r"\b(apply_patch|set-content|add-content|out-file|new-item|remove-item|move-item|copy-item|set-itemproperty)\b",
        c,
    ):
        cats.append("engineering_write")
    if re.search(
        r"\bgit\s+(?:-c\s+\S+\s+|--git-dir(?:=|\s+)\S+\s+)*?(add|commit|reset|checkout|branch\s+-[dD])\b",
        c,
    ):
        cats.append("engineering_write")
    if re.search(
        r"\b(ffprobe|git\s+(status|diff|log|show|ls-files)|rg\s|type\s|get-content\s|select-string\s)",
        c,
    ):
        cats.append("read_only")
    if re.search(
        r"\b(cargo\s+(test|check|clippy|fmt)|python\s+[^\n]*\btest(?:_[\w-]+\.py)?|test_[\w-]+\.py)\b",
        c,
    ):
        cats.append("execution_test")
    return cats or ["unknown"]


def _agents_text(obj):
    p = obj.get("payload") or {}
    s = p.get("state") or {}
    a = s.get("agents_md") if isinstance(s, dict) else None
    return (
        a.get("text")
        if isinstance(a, dict) and isinstance(a.get("text"), str)
        else None
    )


def _merge_event(
    segments: list[dict[str, Any]], index: int, line: int, categories: list[str]
) -> None:
    shell = segments[index]["shell"]
    for event in shell:
        if event["line"] == line:
            event["categories"] = list(dict.fromkeys(event["categories"] + categories))
            return
    shell.append({"line": line, "categories": list(dict.fromkeys(categories))})


def _patch_categories(patch: str) -> list[str]:
    patch = patch.replace("\\n", "\n")
    paths = re.findall(r"(?m)^\*\*\* (?:Update|Add|Delete) File:\s*(\S+)", patch)
    if paths and all(
        Path(name).suffix.lower() in {".md", ".txt", ".rst"} for name in paths
    ):
        return ["authoring_candidate"]
    return ["engineering_write"]


def inspect(path: Path) -> dict[str, Any]:
    entries = []
    malformed = 0
    with path.open(encoding="utf8", errors="replace") as stream:
        rawlines = list(stream)
    for line, raw in enumerate(rawlines, 1):
        try:
            o = json.loads(raw)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if isinstance(o, dict):
            entries.append((line, o))
        else:
            malformed += 1
    meta = next(
        (o.get("payload", {}) for _, o in entries if o.get("type") == "session_meta"),
        {},
    )
    inherited = meta.get("forked_from_ordinal_exclusive")

    def seg(i):
        return {
            "index": i,
            "delegation": {"spawn_agent": 0, "followup_task": 0, "send_message": 0},
            "shell": [],
        }

    segments = [seg(0)]
    idx = 0
    rules = []
    unknown = 0
    for line, o in entries:
        if (
            isinstance(inherited, int)
            and isinstance(o.get("ordinal"), int)
            and o["ordinal"] <= inherited
        ):
            continue
        p = o.get("payload")
        if not isinstance(p, dict):
            p = {}
        typ = p.get("type") or o.get("type")
        if typ == "compacted":
            idx += 1
            segments.append(seg(idx))
            continue
        if (
            typ in ("function_call", "custom_tool_call")
            and p.get("name") in segments[idx]["delegation"]
        ):
            segments[idx]["delegation"][p["name"]] += 1
        if typ == "world_state":
            t = _agents_text(o)
            if t is not None:
                rules.append({"line": line, "clauses": {x: x in t for x in PHRASES}})
        events = []
        if typ == "function_call" and p.get("name") == "exec_command":
            c = _cmd_arg(p.get("arguments"))
            if c is not None:
                events.append(classify(c))
        elif typ == "function_call" and p.get("name") == "apply_patch":
            events.append(_patch_categories(str(p.get("arguments", ""))))
        elif (typ == "custom_tool_call" and p.get("name") == "apply_patch") or (
            typ == "function_call" and p.get("name") == "tools.apply_patch"
        ):
            patch = str(p.get("input", p.get("arguments", "")))
            events.append(_patch_categories(patch))
        elif typ == "custom_tool_call" and p.get("name") == "exec":
            s = str(p.get("input", ""))
            if re.search(r"\b(?:eval\s*\(\s*)?load\s*\(", s, re.I):
                cats = ["indirect_execution_review"]
                if re.search(r"\bffmpeg\s+-", s, re.I):
                    cats.append("media_processing")
                for command in re.findall(r"(?:^|[;{\n]\s*)(git\s+push\b[^;\n]*)", s, re.I):
                    cats.extend(classify(command))
                events.append(cats)
            for match in re.finditer(
                r"tools\.apply_patch\s*\(\s*([`'\"])(.*?)\1", s, re.S
            ):
                events.append(_patch_categories(match.group(2)))
            events.extend(classify(c) for c in _cmds_from_js(s) if c.strip())
        for cats in events:
            unknown += "unknown" in cats
            _merge_event(segments, idx, line, cats)
    return {
        "session_id": meta.get("session_id") or meta.get("id") or "unknown",
        "forked": bool(meta.get("forked_from_id")),
        "segments": segments,
        "agents_rules": rules,
        "malformed_records": malformed,
        "unknown_commands": unknown,
    }


from datetime import datetime

ALLOWED_INTERVENTIONS = {"agent_recovery", "worker_blocker"}

def audit_ledger(path):
    if path is None or not Path(path).is_file():
        return {"status":"unknown","remaining":None,"count":None,"issues":["ledger_missing"],"manual_review":True}
    try: data=json.loads(Path(path).read_text(encoding="utf8"))
    except (OSError,ValueError):
        return {"status":"unknown","remaining":None,"count":None,"issues":["ledger_invalid"],"manual_review":True}
    rows=data.get("interventions") if isinstance(data,dict) else None
    if not isinstance(data,dict) or not isinstance(data.get("task_id"),str) or not data["task_id"].strip() or not isinstance(rows,list):
        return {"status":"unknown","remaining":None,"count":None,"issues":["ledger_schema_invalid"],"manual_review":True}
    issues=[]; count=0; seen=set()
    for i,row in enumerate(rows,1):
        if not isinstance(row,dict): issues.append("entry_invalid"); continue
        if type(row.get("number")) is not int or row["number"]!=i: issues.append("numbering_invalid")
        if row.get("kind") not in ALLOWED_INTERVENTIONS: issues.append("kind_not_eligible")
        for key in ("evidence_ref","scope","exit_condition"):
            if not isinstance(row.get(key),str) or not row[key].strip(): issues.append("field_missing")
        try:
            started=datetime.fromisoformat(row.get("started_at",""))
            if started.tzinfo is None or started.utcoffset() is None: raise ValueError()
        except (ValueError,TypeError):
            issues.append("started_at_invalid"); started=None
        if i>=4:
            ref=row.get("approval_ref"); at=row.get("approved_at")
            if not isinstance(ref,str) or not ref.strip() or not isinstance(at,str) or not at.strip():
                issues.append("approval_missing"); continue
            if ref in seen: issues.append("approval_reused")
            seen.add(ref)
            try:
                approved=datetime.fromisoformat(at)
                if approved.tzinfo is None or approved.utcoffset() is None or started is None: raise ValueError()
                if approved>=started: issues.append("approval_not_prior")
            except (ValueError,TypeError): issues.append("approval_time_invalid")
        count+=1
    invalid=bool(issues)
    return {"status":"review_required" if invalid else "complete","count":count if not invalid else None,
            "remaining":max(0,3-count) if not invalid else None,"issues":sorted(set(issues)),"manual_review":True}

def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("threads", nargs="+")
    a.add_argument("--json", action="store_true")
    a.add_argument("--ledger")
    x = a.parse_args()
    try:
        r = [inspect(find_session(y)) for y in x.threads]
        if x.ledger:
            quota = audit_ledger(x.ledger)
            for report in r: report["quota"] = quota
    except (OSError, ValueError) as e:
        a.error(str(e))
    if x.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for report in r:
            print(
                f"{report['session_id']} malformed={report['malformed_records']} unknown={report['unknown_commands']}"
            )
            for part in report["segments"]:
                counts: dict[str, int] = {}
                for event in part["shell"]:
                    for category in event["categories"]:
                        counts[category] = counts.get(category, 0) + 1
                print(
                    f"  segment={part['index']} delegation={part['delegation']} categories={counts}"
                )
            print(f"  quota={report.get('quota', {'status':'unknown','count':None,'remaining':None,'issues':['ledger_not_supplied']})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
