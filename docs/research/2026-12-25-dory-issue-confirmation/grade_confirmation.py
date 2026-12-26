"""Official SWE-bench grading with pinned images and isolated Windows containers."""
import json
import os
from pathlib import Path
import runpy
import sys
import types


def image_for(tag, images):
    tags = {"swebench/sweb.eval.x86_64." + ident.replace("__", "_1776_") + ":latest": digest
            for ident, digest in images.items()}
    if tag not in tags:
        raise ValueError("unapproved image")
    return tags[tag]


def main():
    raw = json.loads(Path(os.environ["AMP_SWE_IMAGES"]).read_text(encoding="utf-8-sig"))
    images = raw.get("images", raw)
    resource = types.ModuleType("resource")
    resource.RLIMIT_NOFILE = 7
    def setrlimit(kind, limits):
        if kind != resource.RLIMIT_NOFILE:
            raise ValueError("unsupported resource")
    resource.setrlimit = setrlimit
    sys.modules["resource"] = resource
    original_write = Path.write_text
    def write_lf(self, data, encoding=None, errors=None, newline=None):
        return original_write(self, data, encoding=encoding, errors=errors,
                              newline="\n" if newline is None else newline)
    Path.write_text = write_lf
    from docker.models.containers import ContainerCollection
    original_create = ContainerCollection.create
    def create_isolated(self, *args, **kwargs):
        kwargs["image"] = image_for(kwargs["image"], images)
        kwargs.update(network_disabled=True, cap_drop=["ALL"], cap_add=[],
                      security_opt=["no-new-privileges"], pids_limit=128,
                      mem_limit="4g", nano_cpus=2000000000,
                      environment={"PIP_NO_INDEX": "1", "PIP_NO_BUILD_ISOLATION": "1"})
        return original_create(self, *args, **kwargs)
    ContainerCollection.create = create_isolated
    runpy.run_module("swebench.harness.run_evaluation", run_name="__main__")


if __name__ == "__main__":
    main()
