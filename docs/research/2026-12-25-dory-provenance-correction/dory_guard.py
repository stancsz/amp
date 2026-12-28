"""Offline identity guard for the pinned NVIDIA Dory2 BF16 GGUF."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

OFFICIAL_SHA256 = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
EXPECTED_LOOPS = 4
SCALARS = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f",
           7: "?", 10: "Q", 11: "q", 12: "d"}
KEYS = {"general.architecture", "general.name", "dory2.num_loops"}


def metadata(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        def read(n):
            if n < 0 or n > size - f.tell():
                raise ValueError("truncated GGUF")
            data = f.read(n)
            if len(data) != n:
                raise ValueError("truncated GGUF")
            return data

        def num(fmt):
            return struct.unpack("<" + fmt, read(struct.calcsize("<" + fmt)))[0]

        def string(keep):
            n = num("Q")
            if n > size - f.tell() or (keep and n > 1024 * 1024):
                raise ValueError("invalid GGUF string")
            if keep:
                return read(n).decode("utf8")
            f.seek(n, 1)

        def value(kind, keep=False):
            if kind in SCALARS:
                return num(SCALARS[kind])
            if kind == 8:
                return string(keep)
            if kind == 9 and not keep:
                element, count = num("I"), num("Q")
                if element in SCALARS:
                    n = struct.calcsize("<" + SCALARS[element]) * count
                    if n > size - f.tell():
                        raise ValueError("invalid GGUF array")
                    f.seek(n, 1)
                elif element == 8 and count <= (size - f.tell()) // 8:
                    for _ in range(count):
                        string(False)
                else:
                    raise ValueError("unsupported GGUF array")
                return None
            raise ValueError("unsupported GGUF type")

        if read(4) != b"GGUF" or num("I") not in (2, 3):
            raise ValueError("unsupported GGUF header")
        num("Q")  # tensor count
        count = num("Q")
        if count > 1_000_000:
            raise ValueError("invalid metadata count")
        result = {}
        for _ in range(count):
            key = string(True)
            kind = num("I")
            if key in KEYS and key in result:
                raise ValueError("duplicate identity metadata")
            item = value(kind, key in KEYS)
            if key in KEYS:
                result[key] = item
        return result


def validate(fields, digest):
    if digest != OFFICIAL_SHA256:
        raise ValueError("model SHA-256 does not match the pinned official GGUF")
    if fields.get("general.architecture") != "dory2":
        raise ValueError("missing or incorrect Dory2 architecture")
    name = fields.get("general.name")
    if not isinstance(name, str) or "dory2" not in name.lower().replace(" ", ""):
        raise ValueError("missing or incorrect Dory2 name")
    loops = fields.get("dory2.num_loops")
    if type(loops) is not int or loops != EXPECTED_LOOPS:
        raise ValueError("missing or incorrect configured loop count")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    try:
        digest = hashlib.sha256()
        with args.model.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        actual = digest.hexdigest()
        if actual != OFFICIAL_SHA256:
            raise ValueError("model SHA-256 does not match the pinned official GGUF")
        fields = metadata(args.model)
        validate(fields, actual)
    except (OSError, ValueError, struct.error, UnicodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps({"sha256": actual, "metadata": fields,
                      "runtime_execution_verified": False}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
