## In Copilot Cowork

This skill was packaged for Microsoft 365 Copilot Cowork by
`cowork/build_plugin.py`. Cowork doesn't read repository files such as
`CLAUDE.md` or `.mcp.json`, so the shared rules from `CLAUDE.md` are copied
below. Where this section and a skill's local-CLI instructions differ, this
section wins.

- **Wiz MCP connector & OAuth:** The Wiz MCP tools come from this plugin's
  `wiz` connector (`?toolset=core`, read-only). Each user signs in to Wiz with
  their own account on first use. If no Wiz tools are available, tell the user
  to enable the plugin under **Cowork > Sources & Skills > Plugins** and sign
  in to Wiz, then stop.
- **No local shell, git checkout, or `wizcli`:** Cowork runs in Microsoft 365
  (with access to OneDrive/SharePoint files and chat attachments), not on the
  user's local machine.
  - Never try to run `git`, `gh`, `npm`, or `wizcli`.
  - When a skill asks to identify a repository, use the repository name or URL
    from the user's message (or search with `list_code_repositories`) instead
    of running `git remote get-url origin`.
  - In `wiz-remediate`: produce an actionable remediation plan, exact target
    files/lines, and copy-pasteable PR instructions or developer handoff brief
    from Wiz / Green Agent. Skip the local `wizcli` fallback and never claim
    local files were edited.
  - In `wiz-verify-fix`: mark Check 1 (local `wizcli` scan) as skipped because
    Cowork has no local shell or `wizcli`, and run Check 2 (Wiz CI/CD PR scans
    via `list_cicd_scans` / `get_cicd_scan`) and Check 3 (post-deploy Wiz
    issue/finding status via `get_issue`).
  - In `wizos-migrate`: inspect Dockerfiles pasted in chat, attached from
    OneDrive/SharePoint, or fetched from Wiz (`get_image_dockerfile`), and
    return proposed changes rather than editing local files.
- **Tool confirmations:** Cowork may prompt the user to confirm Wiz tool calls.
  User confirmation never authorizes a Wiz write tool — Wiz stays strictly
  read-only.
