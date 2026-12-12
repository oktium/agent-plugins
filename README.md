# Oktium agent plugins

Set up Oktium from Claude Code or Codex. Both plugins connect to the same Oktium MCP server. Face2 lets customers start a live conversation with your team in their browser. Manage your Business and answer calls on the web in [Oktium 4B](https://4b.oktium.com/).

## Build

From this directory, run `python3 build.py`. Python 3 is the only build dependency.

- Edit the skill, icon, onboarding copy, and MCP endpoint in `shared/`.
- Edit platform manifests and client-specific copy in `targets/`. The Claude Code package license is in `targets/claude/LICENSE`.
- Local test packages are generated in `packages/claude` and `packages/codex`. Run the build again after changing a source file.

For local Claude Code testing, run `claude --plugin-dir ./packages/claude` from the repository root and use `/mcp` to connect Oktium.

## Publish

- **GitHub.** Extract `dist/oktium-agent-plugins.zip` at the root of `oktium/agent-plugins` and commit the extracted files, including hidden files. When publishing an update, rebuild and commit the regenerated `packages/claude` with its sources.
- **Claude Code.** Use the public GitHub repository as the plugin bundle source and select the `packages/claude` subfolder. [Claude publishing docs](https://claude.com/docs/plugins/submit)
- **Codex.** Upload `dist/oktium-codex.zip` to the OpenAI plugin draft. [OpenAI submission docs](https://developers.openai.com/plugins/deploy/submission)
