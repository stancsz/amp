# Global AMP thread plan human validation

## Question

Does a trusted Codex session load AMP guidance and require a task declaration before consequential work, including after resume and in a child thread?

## Steps

1. Review the AMP hook commands in Codex and approve only the expected local commands through the host trust interface.
2. Start a fresh disposable project thread. Check the initial AMP guidance, try a harmless read-only inspection, then request a reversible edit. Confirm the edit is held until the task declaration is recorded.
3. Resume the same thread and check that the task and permissions remain intact. Start an independently authorized child with a bounded assignment and repeat the declaration check there.
4. Pause the task or revoke the grant. Confirm the worker stops, then explicitly authorize a new task before continuing. Review the host's hook status and any errors.

## Expected results

The main and child threads receive AMP guidance. A consequential tool is held before declaration, and permitted work can proceed afterward within the user's existing authority. Resume preserves prior task evidence and does not reset the consultation allowance. Unlinked children and missing or untrusted hooks are reported. Watch heartbeats remain thread-only.

## Observations and limits

A disposable unrelated workspace was tested with the installed global configuration and no trust bypass. Codex listed six enabled, trusted user hooks with no reported warnings or errors. The events were SessionStart, UserPromptSubmit, SubagentStart, PreToolUse, PostToolUse and Stop.

A loopback mock Responses fixture completed fresh and resumed turns on the same thread. A child-only command was denied before its declaration. The declaration and a distinct child-only command afterward reached the Windows sandbox, which rejected process creation. The real guard state contained a root record and a child linked to that root, both with the test task declaration. The CLI emitted completed turns; the fixture terminated the process if shutdown stalled after completion. No external inference was used.

The fixture used read-only sandboxing, disabled project documents and app connections, and blocked non-loopback proxy traffic. Successful execution of the shell command was not established. Hook trust and the Stop entry were checked through the host listing. Interactive stop and grant revocation, consultation accounting, and behavior under real model inference remain unverified. The declaration records intent and grants no permission. Follow the steps above to validate these remaining behaviors.
