# Feature and installation audit

Snapshot of 2026-12-27. origin/main source is cd34e74. The original checkout is dirty at a365c41 and is not a clean alternative release. The executable resolved by PATH is `~/.cargo/bin/amp.exe` (0.3.0-dev). Its help reports compiled features; version alone does not establish its source commit. No live inference, installation or configuration changes were performed.

| Feature | Main and installed evidence | Dirty checkout and recommendation |
|---|---|---|
| Provider routing | `src/settings.rs`, `src/config.rs`, `src/main.rs` implement explicit provider selection and independent routine/strong settings. Advisor defaults to Codex; installed help reports Codex enabled. A dispatch validates the provider before sending. | Dirty routing changes exist in `src/provider.rs` and `src/config.rs`. Keep main's explicit routing and one-request boundary. Inspect changes individually before merging. Help does not verify credentials or a successful request. |
| OpenRouter / compatible | `src/openrouter.rs` implements chat completions, text-only external requests, and OpenRouter no-fallback/parameter requirements. Compatible routes require a configured URL, key and model. Installed help says OpenRouter disabled; compatible routing shares that feature. | Dirty checkout contains an untracked `src/openrouter.rs`. Worth retaining as opt-in source functionality, with feature-enabled offline tests before shipping. Endpoint and model availability remain unverified. |
| OpenAI API | `src/openai_api.rs` accepts image and text attachments, rejects audio, and targets the fixed Responses endpoint with `OPENAI_API_KEY`, separate from subscription authentication. Installed help reports it disabled. | Dirty checkout has an untracked implementation too. Preserve the separate billing and credential boundary. Enable only in an intentionally built binary; verify feature-specific tests and actual build identity first. No paid request was made. |
| Strong tier | `src/settings.rs` defaults strong to Codex and gpt-6.3-astra, with separate AMP_STRONG settings. Installed help describes strong as Astra medium. Review fingerprints bind the profile and endpoint in `src/review.rs`. | Useful for explicit high-impact decisions. Configuration and help do not establish model entitlement, actual quality, or latency. Avoid automatic escalation; test resolution offline. |
| AMP verification | Main exposes `amp verify artifact|tests|outcomes` and `amp guard` in `src/verification/` and `src/execution/`. Installed help exposes both. Artifact hashes and test-result parsing support evidence checks; outcome verification can reopen stale evidence. | Dirty `skills/amp/scripts/verify.py` is an additional recovery observation checker, not the native verifier. Consider its narrow recovery checks only with tests and clear overlap analysis. Caller-supplied observations are not independently authenticated. |
| Delegation tooling | Main skill includes `scripts/auto_amp.py`, `consult.py`, `install_hook.py`, `verification_loop.py` and `delivery_gate.py`. Sampled installed files including SKILL.md match main by SHA-256. A user PostToolUse hook referencing auto_amp.py was registered at inspection. Registration does not establish host trust or execution. | Dirty checkout adds `delegation_audit.py` and its test plus `verify.py`; neither sampled extra script is installed or in main. The audit summarizes local session events, which can miss indirect commands. Consider merging the standalone audit after privacy and fixture review. Keep optional delegation and hook activation separate from code availability. |

## Evidence and limits

The comparison used local Git status and revision, source inspection, `amp --version`, `amp --help`, command help, selected file hashes, and the presence of a hook registration. The dirty checkout includes unrelated research and deletions, so its overall diff is unsuitable for wholesale merging. Installed skill equality is established only for the sampled files. The executable's compiled feature set comes from its own help. No provider calls or hook execution were tested.

## Recommendation

Keep main's routing, verification and opt-in providers. Selectively assess the dirty recovery checker and delegation audit for merge using their focused tests. A feature-enabled binary and an explicitly authorized request would be needed to establish end-to-end provider availability. Verify hook behavior separately in an isolated fixture before changing any global configuration.

## Product value and merge decisions

These are expected benefits and tradeoffs from inspection. No comparative product outcomes were measured in this audit.

| Feature | Expected value | Tradeoff | Merge decision |
|---|---|---|---|
| Provider routing | Explicit routes make cost and credential boundaries easier to inspect. | More configuration can produce mismatches or disabled-feature errors. | Keep main; review dirty routing changes only for a demonstrated gap. |
| OpenRouter / compatible | Offers opt-in access to alternate text models. | Additional credentials and endpoint configuration; OpenRouter and OpenAI-compatible reject attachments. | Already in main. No source merge needed for this capability. Enable the feature only in a deliberate build. |
| OpenAI API | Gives API-billed users a direct Responses route. | Separate API billing and key management; audio attachments are rejected. | Already in main. Keep opt-in and preserve separation from subscription credentials. |
| Strong tier | Lets a caller choose a stronger model for consequential decisions. | Potential extra cost and latency, with no measured quality gain here. | Keep main's explicit tier; do not automatically escalate on the strength of this audit. |
| AMP verification | Checks artifact identity and test evidence and helps identify stale outcomes. | Evidence quality depends on the inputs; guard commands must be trusted. | Keep native main implementation. Evaluate the dirty recovery checker only if fixtures show added value beyond native checks. |
| Delegation tooling | The optional audit could make literal delegation and command events easier to review. | Local session access has privacy implications and indirect commands can be missed. Hook registration alone proves no benefit. | Main already has hook and consultation helpers. The separate dirty audit is neither installed nor in main. Consider only a focused, privacy-reviewed merge with fixtures; leave activation separate. |

## Reproducing the local observations

From a checkout with origin/main available, run these read-only commands. The
CLI help reports build capabilities, not provider health. Do not paste environment
variables, credentials, session contents or full hook configuration into reports.

~~~sh
amp --version
amp --help
amp verify --help
amp guard --help
~~~

The following Python 3 command body compares raw installed bytes to Git's
origin/main blobs. Run it from the repository root with Python on standard input.
It prints only relative names and hashes. A missing entry means the file was
absent or the Git lookup failed, so confirm the ref exists with
`git rev-parse --verify origin/main` before interpreting missing results.

~~~python
from pathlib import Path
import hashlib, subprocess
files = ["SKILL.md", "scripts/auto_amp.py", "scripts/consult.py",
         "scripts/verification_loop.py", "scripts/install_hook.py",
         "scripts/delivery_gate.py", "scripts/workspace.py",
         "scripts/verify.py", "scripts/delegation_audit.py"]
for name in files:
    ref = subprocess.run(["git", "show", "origin/main:skills/amp/" + name],
                         capture_output=True)
    path = Path.home() / ".agents/skills/amp" / name
    installed = path.read_bytes() if path.is_file() else None
    def digest(data):
        return hashlib.sha256(data).hexdigest() if data is not None else "missing"
    print(name, digest(installed), digest(ref.stdout if ref.returncode == 0 else None))
~~~

Observed SHA-256 values below are identical in the installed skill and
origin/main for each present file. The two missing files were absent in both.

| Relative file | Installed and origin/main SHA-256 |
|---|---|
| SKILL.md | 14f8db5a68fc7377a493453eb2e0f83760e5771dc9b396b4bcf20c50addea941 |
| scripts/auto_amp.py | 86286b7f3d7976cb3bf6d17b8f04923928462a65ac94388c4294a0f699d258d6 |
| scripts/consult.py | d283560c7eced55c61338acbb129003646ee48764ca2bfd66755cecf7d75e6c0 |
| scripts/verification_loop.py | 38f57dfeb00cc3770ab87a072099bb75500a98862abd3bb95fcaa0fee564a4f8 |
| scripts/install_hook.py | ddd88ddfae342b7b5e74faedea66d1f61b0c1ea5f9d58500e687e79e2b45b10b |
| scripts/delivery_gate.py | b186ce8377d9451779ece9198970ede2ac9b148fce57b4c6f4b016990dba6bb1 |
| scripts/workspace.py | 47f36cf981cea13881e9e34c928f0a621dfca2340f4182402ec4d3626e75a885 |
| scripts/verify.py | missing |
| scripts/delegation_audit.py | missing |

For a sanitized hook registration check, inspect only whether a matching handler
is present. This does not establish whether the host trusts or executes it.

~~~python
from pathlib import Path
import json
p = Path.home() / ".codex/hooks.json"
hooks = json.loads(p.read_text(encoding="utf-8")).get("hooks", {}) if p.is_file() else {}
print("PostToolUse auto_amp registered:",
      any("auto_amp.py" in str(h.get("command", ""))
          for group in hooks.get("PostToolUse", []) for h in group.get("hooks", [])))
~~~
