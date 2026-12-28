"""Offline exact-template token checks using the pinned vocabulary-only helper."""
import argparse
import json
from pathlib import Path
import subprocess

import amp_guidance
from transport import AMP_SYSTEM, messages_for_direct, payload

CONTEXT = 16384
OUTPUT = 2304
MARGIN = 128


class ContextOverflow(ValueError):
    pass


class Counter:
    def __init__(self, executable, model):
        self.proc = subprocess.Popen([str(executable), str(model)], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding="utf8")

    def count(self, packet, arm):
        messages = messages_for_direct(packet)
        if arm == "amp":
            messages.insert(0, {"role": "system", "content": AMP_SYSTEM})
        elif arm != "direct":
            raise ValueError("invalid arm")
        line = json.dumps(payload(messages, "model"), ensure_ascii=False)
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        count = int(self.proc.stdout.readline().strip())
        if count <= 0 or count + OUTPUT + MARGIN > CONTEXT:
            raise ContextOverflow(f"context overflow: {count} prompt tokens")
        return count

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=30)
        if self.proc.returncode:
            raise ValueError("token counter failed")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("helper", type=Path)
    p.add_argument("model", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    import run
    amp_guidance.verify_sources()
    issues = json.loads(args.prompts.read_text(encoding="utf8"))
    counter = Counter(args.helper, args.model)
    rows = []
    try:
        for issue in issues:
            base = run.base_packet(issue, [])
            for arm in ("amp", "direct"):
                packet = amp_guidance.enabled(base) if arm == "amp" else base
                try:
                    count = counter.count(packet, arm)
                    rows.append({"case": issue["instance_id"], "arm": arm, "tokens": count, "fits": True})
                except ValueError as exc:
                    rows.append({"case": issue["instance_id"], "arm": arm, "error": str(exc), "fits": False})
    finally:
        counter.close()
    with args.output.open("x", encoding="utf8") as f:
        json.dump(rows, f, indent=2)
    print("Fits", sum(r["fits"] for r in rows), "/", len(rows))


if __name__ == "__main__":
    main()
