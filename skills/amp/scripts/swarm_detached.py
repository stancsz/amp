"""Local detached-run receipts and cooperative stop requests."""
import json
import contextlib
import os
import subprocess
import sys
import time
import uuid


def hidden():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def write(path, value):
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(temp, path)


def root(project):
    return project / ".amp" / "swarm-detached"


def current(project):
    base = root(project)
    token = json.loads((base / "current.json").read_text(encoding="utf-8"))["id"]
    if not isinstance(token, str) or len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
        raise RuntimeError("invalid detached run identity")
    return base / token


def state(run):
    return json.loads((run / "status.json").read_text(encoding="utf-8"))


def alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x00100000, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5
        try:
            return kernel.WaitForSingleObject(handle, 0) == 0x102
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def refresh(run, lock):
    record = state(run)
    if record["state"] == "starting" and not alive(record.get("pid")):
        update(run, "interrupted")
    elif record["state"] == "running":
        try:
            with lock(run, "lifetime.lock"):
                update(run, "interrupted")
        except RuntimeError:
            pass
    return state(run)


@contextlib.contextmanager
def lifetime(project, token, lock):
    with contextlib.ExitStack() as stack:
        with lock(root(project), "launch.lock", wait=True):
            run = child_run(project, token)
            stack.enter_context(lock(run, "lifetime.lock"))
        yield run


def update(run, phase, **fields):
    write(run / "status.json", {"id": run.name, "state": phase, "updated": int(time.time()), **fields})


def inspect(project, lock=None):
    run = current(project)
    if lock:
        with lock(root(project), "launch.lock", wait=True):
            refresh(run, lock)
    result = state(run)
    result["stop_requested"] = (run / "stop").exists()
    result["directory"] = str(run)
    log = run / "progress.log"
    if log.exists():
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 8192))
            lines = stream.read().decode("utf-8", errors="replace").splitlines()
        result["progress"] = [line for line in lines if line.startswith("[swarm] ")][-10:]
    return result


def stop(project, lock=None):
    run = current(project)
    if state(run)["state"] in {"starting", "running", "awaiting_delivery"}:
        (run / "stop").touch(exist_ok=True)
    return inspect(project, lock)


def child_run(project, token):
    run = current(project)
    if run.name != token or state(run)["state"] != "starting" or (run / "stop").exists():
        raise RuntimeError("detached startup cancelled or superseded")
    return run


def launch(project, argv, lock):
    base = root(project)
    base.mkdir(parents=True, exist_ok=True)
    with lock(base, "launch.lock", wait=True):
        if (base / "current.json").exists() and refresh(current(project), lock)["state"] in {"starting", "running", "awaiting_delivery"}:
            raise RuntimeError("detached run already active; inspect or stop it first")
        token = uuid.uuid4().hex
        run = base / token
        run.mkdir()
        update(run, "starting")
        write(base / "current.json", {"id": token})
        options = {"stdin": subprocess.DEVNULL, "close_fds": True}
        if os.name == "nt":
            options["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            options["start_new_session"] = True
        try:
            with (run / "result.json").open("wb") as out, (run / "progress.log").open("wb") as err:
                process = subprocess.Popen([sys.executable, "-B", *argv, "--_detached-child", token],
                                           stdout=out, stderr=err, **options)
            update(run, "starting", pid=process.pid)
        except BaseException:
            update(run, "failed")
            raise
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        receipt = state(run)
        if receipt["state"] in {"running", "completed", "awaiting_delivery"}:
            return inspect(project, lock)
        if process.poll() is not None:
            if receipt["state"] == "starting":
                update(run, "failed", exit_code=process.returncode)
            raise RuntimeError(f"detached startup failed; inspect {run}")
        time.sleep(0.1)
    raise RuntimeError(f"detached startup not confirmed; inspect {run} before retrying")
