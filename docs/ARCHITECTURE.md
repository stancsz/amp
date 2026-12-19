# Architecture

The M0 binary only identifies itself. The planned Rust request path resolves local settings, prepares media, validates capabilities and budgets, dispatches once, validates completion and records usage. No external skill framework, daemon, inherited state, tool calls, automatic retries or fallback.

Reject impossible budgets before dispatch. Classify an interrupted stream as incomplete and a timeout after dispatch as uncertain. Keep partial responses out of successful output. Return text by default and structured results on request.
