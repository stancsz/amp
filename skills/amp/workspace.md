## Set up the working files

During authorized global setup, merge the working-note instructions below into the host's global `AGENTS.md` once. Preserve existing rules and verify both filenames. Installation alone leaves global instructions unchanged. Follow this workflow whenever amp is active, even without global setup.

From the target project's root, the default installation works in PowerShell and POSIX shells. Replace the example task ID for each new task.

```sh
python "$HOME/.agents/skills/amp/scripts/workspace.py" 2026-12-20-export-check
```

At the start of substantive work, run the command above once. For other installations use `python "<amp-skill-dir>/scripts/workspace.py" <task-id>` from the project root. Substitute this skill's directory and a unique lowercase task slug such as `2026-12-20-export-check`. Reuse the slug on resume and include it in handoffs. The helper creates only missing notes under `.amp/private-notes/<project-id>/` by default and prints both paths. Set `AMP_NOTES_DIR` to override the base. Relative paths resolve from the project root. Legacy global notes remain untouched. Set the override to the original base to resume them. If Python is unavailable, use the same private layout manually with a stable workspace ID.

1. Before the first substantive action, read both files. Check relevant lessons against the current workspace. Write the goal, acceptance checks, first action and any lesson that changes the plan in `SCRATCH.md`. On resume, verify the last result and continue from the recorded next action.
2. Work from that plan. After a failed attempt, record what failed and the next distinguishing check before retrying. After Astra responds, summarize the suggested steps, mark each pending, then record the result or reason for rejection. Update progress and the next action when evidence changes the plan.
3. Before handoff or delivery, compare each acceptance check with observed results. Leave a concrete next action for unfinished work or summarize completion. Promote only reusable, verified findings into `MEMORY.md` with a date and evidence reference. Correct stale lessons and skip duplicate entries.

For example, if a test filter ran zero tests, record the failed filter and next check in scratch. Once the corrected filter runs the intended test, save the verified command and test name in memory if they will help future tasks. Exclude secrets, raw conversations and private artifacts.

The optional amp task journal is separate. Creating notes never creates a journal, authorizes a consultation or resets its allowance. Follow the journal replay rules below when applicable.

## Maintain the current project's working knowledge

Apply these soft word budgets in the project where the user is working. Use its private task scratch and project memory. For shared guides consider only the relevant existing repository skill and its recovery guide, respecting filename case and local instructions. Skip absent guides. Do not trim the installed amp bundle, unrelated skills or other projects. Review on schedule and whenever over budget. Count words approximately. Never truncate or block delivery to hit a number.

| Project file | Target | Soft cap | Review |
|---|---:|---:|---|
| SKILL.md | 1000 | 1500 | After behavior changes |
| SCRATCH.md | 300 | 600 | Each milestone |
| MEMORY.md | 500 | 1000 | Every five distinct completed tasks |
| RECOVERY.md | 300 | 500 | After recurring failures |

At milestones consolidate repeated attempts. Preserve intent, corrections, constraints, current bet, failed assumptions, verified results and evidence, pending advice, consultation state, open and blocked outcomes and next check. Compare against the request afterward and restore omissions. Leave journals, receipts, proofs and user-authored history intact.

At verified completion record the task ID once in private project memory. Check past review records to avoid recounting resumed tasks. At five distinct IDs revalidate lessons, merge duplicates, correct contradictions and archive the review date and covered IDs before clearing the tally. Retain each reusable lesson's condition, action, dated evidence and exception. Recheck before reuse.

When shared edits are in scope, promote verified transferable lessons into the relevant repository guide. Merge overlapping rules, move lengthy examples to references and keep recovery triggers, actions and exit conditions. Verify links and affected behavior. Otherwise retain the recommendation privately.

Append sanitized historical detail to private `archive/YYYY-MM.md` beside project memory with date, task ID and evidence references. Verify the saved entry before shortening active notes and leave a pointer. If saving fails or relevance is uncertain, keep the original. Never move unresolved commitments out of active notes.
