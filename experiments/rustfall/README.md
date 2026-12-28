# Orbit

Orbit is the MCP client name for [CursorTouch Windows MCP](https://github.com/CursorTouch/Windows-MCP). The client starts the server directly over stdio. Windows MCP handles desktop observation and input. The client manages tool selection and approvals.

## Connect on Windows

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make sure the client can find `uvx` on PATH. Open this trusted workspace in a new Codex session to load the [project configuration](../../.codex/config.toml). First use may download the package.

For another MCP client, configure the server named `orbit` with command `uvx` and arguments `["windows-mcp==0.8.5", "serve"]`. Replace any old launcher entry. Only connect clients you trust with desktop access.

When upgrading, change the version in the project configuration, initialize a stdio session, list tools and check clean shutdown before testing desktop actions.

## Archive

The [previous driver notes](README.legacy.md), legacy/ crate, Amp Up, scripts, findings and dated experiments through E122 are historical. Their commands and measurements apply to the retired driver. The old action plan is closed.
