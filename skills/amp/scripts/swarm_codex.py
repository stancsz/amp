"""Local Codex app-server transport for AMP Swarm.

Only the caller authorizes and records sends. A timeout after turn/start has
unknown delivery status and must be reconciled before retrying.
"""
import json
import os
import queue
import shutil
import subprocess
import threading
import uuid
import time
import tomllib
from pathlib import Path
from swarm_detached import hidden


class CodexError(RuntimeError):
    """A transport or protocol failure."""


class DeliveryUncertain(CodexError):
    """A turn may have started. Reconcile before retrying."""


class CompletedWithoutAnswer(RuntimeError):
    """The identified turn completed, but supplied no final answer."""
    def __init__(self, turn_id):
        super().__init__(f"completed turn {turn_id} has no final answer")
        self.turn_id = turn_id


def mxc_explicitly_disabled(cwd):
    """Honor explicit opt-outs in user and project configuration layers."""
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    paths = [home / "config.toml"]
    paths.extend(parent / ".codex/config.toml" for parent in (Path(cwd), *Path(cwd).parents))
    def disabled(value):
        if not isinstance(value, dict):
            return False
        features = value.get("features")
        return ((isinstance(features, dict) and features.get("prefer_mxc") is False)
                or any(disabled(child) for child in value.values() if isinstance(child, dict)))
    for path in dict.fromkeys(paths):
        try:
            with path.open("rb") as stream:
                if disabled(tomllib.load(stream)):
                    return True
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as exc:
            raise CodexError("cannot verify Windows sandbox configuration") from exc
    return False


def effective_mxc_opt_out(response):
    config = response.get("config", {})
    origins = response.get("origins", {})
    if not isinstance(config, dict) or not isinstance(origins, dict):
        raise CodexError("cannot verify effective Windows sandbox configuration")
    features = config.get("features", {})
    return (isinstance(features, dict) and features.get("prefer_mxc") is False
            and ("features.prefer_mxc" in origins or "features" in origins))


class Codex:
    def __init__(self, cwd: Path, timeout: float = 180, writable: bool = False, turn_timeout=None,
                 check_windows=True):
        self.cwd = Path(cwd).resolve()
        self.timeout = timeout
        self.turn_timeout = turn_timeout or timeout
        self.completed_checks = {}
        self.writable = writable
        self.check_windows = check_windows
        self.proc = None
        self._queue = queue.Queue()
        self._events = []
        self._id = 0
        self._threads = set()
        self._active_turns = {}
        self._state_lock = threading.Lock()
        self._write_lock = threading.Lock()
        self._steer_responses = queue.Queue()

    def __enter__(self):
        executable = shutil.which("codex")
        if not executable:
            raise CodexError("codex executable not found")
        try:
            self._connect(executable)
            if os.name == "nt" and self.check_windows:
                readiness = self._request("windowsSandbox/readiness", {}).get("status")
                if readiness != "ready":
                    if readiness != "notConfigured" or mxc_explicitly_disabled(self.cwd):
                        raise CodexError("Windows sandbox unavailable or native isolation explicitly disabled")
                    config = self._request("config/read", {"cwd": str(self.cwd), "excludeOrigins": False})
                    if effective_mxc_opt_out(config):
                        raise CodexError("native Windows isolation explicitly disabled")
                    self.close()
                    self._connect(executable, prefer_mxc=True)
                    if self._request("windowsSandbox/readiness", {}).get("status") != "ready":
                        raise CodexError("Windows native sandbox is not ready")
        except Exception:
            self.close()
            raise
        return self

    def _connect(self, executable, prefer_mxc=False):
        self._queue = queue.Queue()
        self._events = []
        command = [executable, "app-server"]
        if prefer_mxc:
            command.extend(["-c", "features.prefer_mxc=true"])
        self.proc = subprocess.Popen(
            command, cwd=self.cwd, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            encoding="utf-8", bufsize=1, **hidden(),
        )
        threading.Thread(target=self._read, args=(self.proc.stdout, self._queue), daemon=True).start()
        self._request("initialize", {"clientInfo": {"name": "amp_swarm", "version": "1.0"},
                                     "capabilities": {}})
        self._write({"method": "initialized"})

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=5)
            for stream in (self.proc.stdin, self.proc.stdout):
                if stream:
                    stream.close()
            self.proc = None

    def _read(self, stream, events):
        try:
            for line in stream:
                obj = json.loads(line)
                if isinstance(obj, dict) and isinstance(obj.get("id"), str) and obj["id"].startswith("swarm-steer-"):
                    self._steer_responses.put(obj)
                else:
                    events.put(obj)
        except (ValueError, OSError):
            pass
        finally:
            events.put(None)

    def _write(self, obj):
        try:
            with self._write_lock:
                self.proc.stdin.write(json.dumps(obj) + "\n")
                self.proc.stdin.flush()
        except (AttributeError, OSError, ValueError) as exc:
            raise CodexError("app-server write failed") from exc

    def _receive(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CodexError("app-server timeout")
        try:
            obj = self._queue.get(timeout=remaining)
        except queue.Empty as exc:
            raise CodexError("app-server timeout") from exc
        if not isinstance(obj, dict):
            raise CodexError("app-server closed or invalid response")
        # No approvals or other server-initiated operations are authorized.
        if "method" in obj and "id" in obj:
            self._write({"id": obj["id"], "error": {"code": -32601, "message": "Unsupported request"}})
            return {}
        return obj

    def _request(self, method, params):
        self._id += 1
        request_id = self._id
        self._write({"id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + self.timeout
        while True:
            obj = self._receive(deadline)
            if obj.get("id") == request_id:
                if "error" in obj or not isinstance(obj.get("result"), dict):
                    raise CodexError(f"app-server rejected {method}")
                return obj["result"]
            if "method" in obj:
                self._events.append(obj)

    def _settings(self):
        return {"cwd": str(self.cwd), "model": "gpt-6-luna",
                "approvalPolicy": "never", "sandbox": "workspace-write" if self.writable else "read-only"}

    def _check_policy(self, result):
        sandbox = result.get("sandbox")
        expected = "workspaceWrite" if self.writable else "readOnly"
        if not isinstance(sandbox, dict) or sandbox.get("type") != expected:
            raise CodexError(f"effective sandbox incompatible with requested {expected}")
        if result.get("approvalPolicy") != "never":
            raise CodexError("effective approval policy incompatible with requested never")
        if sandbox.get("networkAccess", False) is not False:
            raise CodexError("effective sandbox permits network access")
        cwd = result.get("cwd")
        if not isinstance(cwd, str) or Path(cwd).resolve() != self.cwd:
            raise CodexError("effective working directory differs from approved workspace")
        roots = sandbox.get("writableRoots", [])
        if not isinstance(roots, list):
            raise CodexError("invalid effective writable roots")
        for root in roots:
            if not isinstance(root, str):
                raise CodexError("invalid effective writable root")
            resolved = Path(root).resolve()
            if resolved != self.cwd and self.cwd not in resolved.parents:
                raise CodexError("effective sandbox permits writes outside approved workspace")

    def read_thread(self, thread_id):
        result = self._request("thread/read", {"threadId": thread_id, "includeTurns": True})
        thread = result.get("thread", {})
        if thread.get("id") != thread_id:
            raise CodexError("unexpected approval thread id")
        return thread

    def preflight(self):
        # Ephemeral and no turn. Reject an incompatible host policy before
        # creating persistent worker threads or acquiring project ownership.
        result = self._request("thread/start", {**self._settings(), "ephemeral": True})
        self._check_policy(result)
        self._thread_id(result)

    @staticmethod
    def _thread_id(result):
        thread = result.get("thread", {})
        tid = thread.get("id")
        if not isinstance(tid, str) or not tid:
            raise CodexError("missing thread id")
        if result.get("model") != "gpt-6-luna":
            raise CodexError("unexpected model")
        return tid

    def start(self, title: str) -> str:
        if not title.strip():
            raise CodexError("empty thread title")
        result = self._request("thread/start", {**self._settings(), "ephemeral": False})
        self._check_policy(result)
        tid = self._thread_id(result)
        self._request("thread/name/set", {"threadId": tid, "name": title})
        self._threads.add(tid)
        return tid

    def active_turn(self, thread_id):
        with self._state_lock:
            return self._active_turns.get(thread_id)

    def steer(self, thread_id, expected_turn_id, prompt):
        if not expected_turn_id or self.active_turn(thread_id) != expected_turn_id or not prompt.strip():
            raise CodexError("active turn changed before steering")
        request_id = "swarm-steer-" + uuid.uuid4().hex
        try:
            self._write({"id": request_id, "method": "turn/steer", "params": {
                "threadId": thread_id, "expectedTurnId": expected_turn_id,
                "input": [{"type": "text", "text": prompt, "text_elements": []}]}})
            deadline = time.monotonic() + self.timeout
            while True:
                response = self._steer_responses.get(timeout=max(0, deadline - time.monotonic()))
                if response.get("id") != request_id:
                    if time.monotonic() >= deadline:
                        raise queue.Empty
                    continue
                if "error" in response or not isinstance(response.get("result"), dict):
                    raise CodexError("turn/steer unsupported or rejected")
                if response["result"].get("turnId") != expected_turn_id:
                    raise CodexError("unexpected steered turn identity")
                return response["result"]
        except (queue.Empty, CodexError) as exc:
            raise DeliveryUncertain("steering rejected or uncertain; inspect active turn before any retry") from exc

    def turn(self, thread_id: str, prompt: str) -> str:
        if not thread_id or not prompt.strip():
            raise CodexError("thread and prompt required")
        if thread_id not in self._threads:
            result = self._request("thread/resume", {"threadId": thread_id, "excludeTurns": True, **self._settings()})
            self._check_policy(result)
            if self._thread_id(result) != thread_id:
                raise CodexError("unexpected thread id")
            self._threads.add(thread_id)
        try:
            result = self._request("turn/start", {"threadId": thread_id,
                "input": [{"type": "text", "text": prompt, "text_elements": []}],
                "model": "gpt-6-luna", "effort": "medium", "approvalPolicy": "never"})
            turn_id = result["turn"]["id"]
            with self._state_lock:
                self._active_turns[thread_id] = turn_id
            deadline = time.monotonic() + self.turn_timeout
            messages = []
            checks = []
            while True:
                if self._events:
                    obj = self._events.pop(0)
                else:
                    obj = self._receive(deadline)
                params = obj.get("params", {})
                if params.get("threadId") != thread_id:
                    continue
                if obj.get("method") == "item/completed" and params.get("turnId") == turn_id:
                    item = params.get("item", {})
                    if item.get("type") == "commandExecution" and item.get("exitCode") == 0:
                        checks.append(item.get("command", ""))
                    if item.get("type") == "agentMessage" and isinstance(item.get("text"), str) and item.get("phase") in (None, "final_answer"):
                        messages.append(item["text"])
                    continue
                if obj.get("method") != "turn/completed":
                    continue
                turn = params.get("turn", {})
                if turn.get("id") != turn_id:
                    continue
                if turn.get("status") != "completed":
                    raise CodexError("turn did not complete")
                if not messages:
                    messages = [item["text"] for item in turn.get("items", [])
                                if item.get("type") == "agentMessage" and isinstance(item.get("text"), str)
                                and item.get("phase") in (None, "final_answer")]
                if not checks:
                    checks = [item.get("command", "") for item in turn.get("items", [])
                              if item.get("type") == "commandExecution" and item.get("exitCode") == 0]
                self.completed_checks[thread_id] = [c[:1000] for c in checks if isinstance(c, str) and c.strip()]
                if not messages:
                    raise CompletedWithoutAnswer(turn_id)
                return messages[-1]
        except (CodexError, KeyError) as exc:
            raise DeliveryUncertain("turn delivery uncertain; inspect thread before retrying") from exc
        finally:
            with self._state_lock:
                self._active_turns.pop(thread_id, None)
