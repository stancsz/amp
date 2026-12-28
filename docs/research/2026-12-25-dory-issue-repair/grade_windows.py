"""Run unmodified SWE-bench 4.1 grading with Windows host and isolated containers."""
from pathlib import Path
import runpy
import sys
import types

# Unix descriptor limits are unavailable on Windows and do not affect tests.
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
    kwargs.update(network_disabled=True, cap_drop=["ALL"], cap_add=[],
                  security_opt=["no-new-privileges"], pids_limit=128,
                  mem_limit="4g", nano_cpus=2000000000,
                  environment={"PIP_NO_INDEX": "1", "PIP_NO_BUILD_ISOLATION": "1"})
    return original_create(self, *args, **kwargs)
ContainerCollection.create = create_isolated

runpy.run_module("swebench.harness.run_evaluation", run_name="__main__")
