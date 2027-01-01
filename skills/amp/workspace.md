## Optional workspace

Use persistent files for continuity, consultations or an explicit audit. If `scripts/focus.py` already loaded the files, reuse them.

From the target project's root, the default installation works in PowerShell and POSIX shells. Replace the example task ID for each new task.

```sh
python "$HOME/.agents/skills/amp/scripts/workspace.py" 2026-12-20-export-check
```

When persistent state is needed, run the command above once. For other installations use `python "<amp-skill-dir>/scripts/workspace.py" <task-id>` from the project root. Substitute this skill's directory and a unique lowercase task slug such as `2026-12-20-export-check`. Reuse the slug on resume and include it in handoffs. The helper prints both note paths. The default private store is `.amp/private-notes/<project-id>/` in the project. No access to `~/.codex` is required. Set `AMP_NOTES_DIR` to override the base. Relative paths resolve from the project root. The helper ignores the private store in Git. Keep the setting consistent across commands and resumes. Existing global notes remain untouched. To resume a legacy global task, explicitly point the override at its original project-notes base.

On resume, check existing notes against the current instructions and actual files. Record only what a later session needs to continue, including unresolved decisions, evidence and the next action. Keep secrets and raw conversations out of notes. Promote only verified, reusable findings to memory.

The optional amp task journal is separate. Creating notes never creates a journal, authorizes a consultation or resets its allowance. Replay any existing journal before resuming.

## Project memory

Keep only reusable, verified lessons with a date and evidence reference. Correct stale guidance when encountered. Skip duplicate summaries, periodic rewrites and task counts. Preserve earlier evidence if notes need to be shortened.
