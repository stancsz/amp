---
name: project-goals
description: Define observable success for a project or substantial change, including a baseline, target and outcomes that must be protected.
---

# Project goals

Start with the outcome a person should experience. Identify the smallest change that would count as success. Check the request, project documentation and existing acceptance tests before adding criteria.

For each important outcome, establish the following.

- **Measure** what the user can observe, under which conditions and with which tool or example.
- **Baseline** the current behavior using a representative case. Mark missing data as unknown.
- **Target** the requested threshold or a concrete pass condition. Label proposed numbers as proposals. If a threshold is missing, use a direct comparison and report the difference.
- **Protect** an outcome that optimizing the main measure could damage. Define how to detect a regression.

For qualitative goals, describe an example that passes and a near miss that fails. For subsystem work, explain how the local measure contributes to the overall outcome.

For example, make a notes search faster on the same saved queries and corpus. Compare median latency before and after under the same cache conditions. Require every previously matched reference note to remain findable. A faster search that silently skips older notes fails.

Use the criteria to choose the work and verify the result. Report what passed, what regressed and what remains unknown. Keep the criteria inline unless the task needs a reusable specification.
