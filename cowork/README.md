# Microsoft 365 Copilot Cowork Plugin (Experimental)

> 🧪 **Experimental:** Schema-validated against Microsoft Teams Unified App
> Manifest `v1.29` and verified by offline tests (`tests/cowork-plugin.sh`),
> but not yet live-uploaded or tested inside a Microsoft 365 Copilot Cowork
> tenant.
>
> 🔒 **Read-only on Wiz · Zero secrets in the `.zip`:** Bundles the read-only
> `wiz` MCP connector (`https://mcp.app.wiz.io/?toolset=core`) and all six Wiz
> skills (with `CLAUDE.md` rules and color-coded formatting) into a standard
> Microsoft 365 app package.

Microsoft 365 Copilot Cowork doesn't read local repository files (`.mcp.json`,
`CLAUDE.md`, or `.claude/skills/`). Instead, it loads **plugins** (`.zip`)
declaring `agentSkills` and `agentConnectors`.

**Jump to:**
[Skill Matrix](#how-the-6-skills-work-in-copilot-cowork) ·
[Build](#build-the-zip-package) ·
[Auth (DCR vs. Vault)](#authentication-oauth-only) ·
[Upload & Enable](#upload-and-enable-in-copilot-cowork) ·
[Prompts](#copy-paste-prompts-to-try-in-copilot-cowork) ·
[Troubleshooting](#troubleshooting)

---

### What `cowork/build_plugin.py` packages

- `manifest.json` — Microsoft Teams / M365 Unified App Manifest `v1.29`
- `wiz` MCP connector — `https://mcp.app.wiz.io/?toolset=core` (zero write tools)
- All 6 Wiz skills from `.claude/skills/`, enriched with `cowork/skill-notes.md` and `CLAUDE.md` rules
- Icons (`color.png` `192x192`, `outline.png` `32x32`) — generated or custom PNGs

## How the 6 skills work in Copilot Cowork

Because Cowork runs in Microsoft 365 (with access to OneDrive, SharePoint, and
M365 context) rather than on a developer laptop, it has no local shell, git
checkout, or `wizcli`. Every skill stays strictly **read-only** on Wiz:

| Skill | In Copilot Cowork | Notes vs. Claude Code |
| --- | --- | --- |
| `wiz-triage-issues` | **Full support** — tenant-wide triage cards, clickable Wiz Issue & Explorer links, attack paths, and Green Agent remediation plans | Identical to Claude Code; pair with M365 to draft executive summaries, emails, or Teams briefs |
| `wiz-code-to-cloud` | **Full cloud support** — internet exposure, blast radius, workload identities, effective permissions, and named connected repos | Uses repo names/URLs from your prompt (`list_code_repositories`) instead of local `git remote` |
| `wiz-threat-impact` | **Full cloud support** — Threat Center advisories, CVEs, supply-chain checks, SBOMs, and connected repos | Skips local repo grep; checks live Wiz tenant & connected repos |
| `wiz-remediate` | **Plan & diff mode** — pulls Green Agent (`remediation_skill`) / Wiz remediation plans, exact files/lines, and PR instructions for connected repos | No local `wizcli` fallback or direct file edits; outputs ready-to-send fix plans for developers |
| `wiz-verify-fix` | **Checks 2 & 3** — checks Wiz CI/CD PR scans (`list_cicd_scans` / `get_cicd_scan`) and post-deploy Wiz issue status (`get_issue`) | Marks Check 1 (local `wizcli` scan) as skipped |
| `wizos-migrate` | **Guidance & diff mode** — calls `migrate_wizos_image_skill` on Dockerfiles pasted in chat, attached from OneDrive/SharePoint, or fetched from Wiz | Outputs proposed Dockerfile diffs instead of editing a local repo |

## Build the `.zip` package

Requires **Python 3.8+** only (standard library — no `pip install` needed).

### Windows (PowerShell)

```powershell
# Preview manifest and validate without writing
python cowork\build_plugin.py `
  --privacy-url https://contoso.example/privacy `
  --terms-url https://contoso.example/terms `
  --dry-run

# Build wiz-claude-mcp-cowork.zip
python cowork\build_plugin.py `
  --privacy-url https://contoso.example/privacy `
  --terms-url https://contoso.example/terms
```

### macOS / Linux

```bash
# Preview manifest and validate without writing
python3 cowork/build_plugin.py \
  --privacy-url https://contoso.example/privacy \
  --terms-url https://contoso.example/terms \
  --dry-run

# Build wiz-claude-mcp-cowork.zip
python3 cowork/build_plugin.py \
  --privacy-url https://contoso.example/privacy \
  --terms-url https://contoso.example/terms
```

### Build options

| Option | Meaning |
| --- | --- |
| `--privacy-url`, `--terms-url` | **Required.** Your organization's HTTPS privacy and terms pages (required by the Microsoft 365 manifest). |
| `--website-url` | Developer website HTTPS URL (default: `--privacy-url`). |
| `--developer-name` | Shown in Cowork, max 32 characters (default: `Wiz Workshop`). |
| `--url URL` | Wiz MCP endpoint (default: `https://mcp.app.wiz.io/?toolset=core`). Member tenants: `https://mcp.app.wiz.io/tenant/<TENANT_ID>?toolset=core`. |
| `--oauth-reference-id ID` | Use a pre-registered OAuth client (`OAuthPluginVault`); omit to use Dynamic Client Registration (see Auth below). |
| `--skills LIST` | Comma-separated subset of skills to bundle (default: all 6 skills). |
| `--version X.Y.Z` | Manifest version (default: `1.0.0`). Bump this when uploading an updated package to the same tenant. |
| `--id GUID` | Package GUID. Keep the default unless your tenant already uses it. |
| `--out FILE`, `--force` | Output path (default: `wiz-claude-mcp-cowork.zip`); `--force` overwrites an existing file. |
| `--color-icon`, `--outline-icon` | Custom PNGs at exact sizes (`192x192` color, `32x32` white-on-transparent outline). |

The builder validates every field against Microsoft's v1.29 manifest limits and
`ASKILL-*` rules and writes nothing if any check fails. Identical inputs always
produce byte-identical `.zip` files.

## Authentication (OAuth only)

Copilot Cowork connectors authenticate per user with **OAuth**. Custom HTTP
headers are not supported, so Wiz service-account headers (`Wiz-Client-Id` /
`Wiz-Client-Secret` / `Wiz-DataCenter`) and API-key auth cannot be used in
Cowork. Each user signs in with their own Wiz account on first use and is
scoped to their own Wiz role and projects.

On the Wiz OAuth consent screen, approve **`read:all`** (and `offline_access`
if prompted) and leave optional permissions such as
`create:penetration_test_findings` **unticked**.

### Option 1: Dynamic Client Registration (default)

When `--oauth-reference-id` is omitted, the manifest leaves out `authorization`
so Cowork registers an OAuth client automatically via **Dynamic Client
Registration (DCR)**.

Wiz publishes full RFC 8414 / RFC 7591 discovery metadata at
`https://mcp.app.wiz.io/.well-known/oauth-authorization-server`:
- `registration_endpoint`: `https://mcp.app.wiz.io/oauth2/register`
- `authorization_endpoint`: `https://mcp.app.wiz.io/oauth2/authorize`
- `token_endpoint`: `https://mcp.app.wiz.io/oauth2/token`
- `code_challenge_methods_supported`: `["S256"]`

### Option 2: Pre-registered OAuth client (`--oauth-reference-id`)

If your organization disables DCR or wants the connector to also work in
Microsoft 365 Copilot Chat (which requires pre-registered OAuth):

1. Register an OAuth client for `https://mcp.app.wiz.io` using the **Microsoft
   365 Agents Toolkit** (or Developer Portal), setting authorization URL
   `https://mcp.app.wiz.io/oauth2/authorize`, token URL
   `https://mcp.app.wiz.io/oauth2/token`, PKCE (`S256`), scopes
   `read:all offline_access`, and usage **Any Microsoft 365 Organization**.
2. Pass the resulting vault reference ID to `build_plugin.py`:

```bash
python3 cowork/build_plugin.py \
  --privacy-url https://contoso.example/privacy \
  --terms-url https://contoso.example/terms \
  --oauth-reference-id <YOUR_REFERENCE_ID> \
  --force
```

## Upload and enable in Copilot Cowork

### Personal testing (fastest)

1. Open **Microsoft 365 Copilot Cowork**.
2. Select **Plugins** > **Add** > **Upload** and choose
   `wiz-claude-mcp-cowork.zip`.
3. Select the uploaded plugin, click **Share**, and choose **Only you**.
4. Turn the plugin on under **Cowork > Sources & Skills > Plugins**.
5. Run your first Wiz prompt and sign in to Wiz when prompted.

### Organization-wide rollout (M365 admin)

1. Open the **Microsoft 365 admin center**.
2. Go to **Manage apps > Upload custom app** (or **Agents > Tools > Registry >
   Upload**) and upload `wiz-claude-mcp-cowork.zip`.
3. Deploy the plugin to specific users, security groups, or your entire
   organization.
4. Users turn it on under **Cowork > Sources & Skills > Plugins** and sign in
   to Wiz on first use (requires a Microsoft 365 Copilot license).

If you have Microsoft's Work IQ Dev Tools CLI (`wiqd`), you can also run
Microsoft's deep validator before uploading:

```bash
wiqd plugin validate --mode deep wiz-claude-mcp-cowork.zip
```

## Copy-paste prompts to try in Copilot Cowork

1. **Issue triage + Green Agent remediation plans (`wiz-triage-issues`):**
   ```text
   Triage my top 5 critical open Wiz issues. For each one, include direct Wiz issue and resource links, why it matters, and the Green Agent remediation plan (or Wiz's remediation steps if Green Agent hasn't analyzed it yet).
   ```
2. **Internet exposure & blast radius (`wiz-code-to-cloud`):**
   ```text
   Which of my cloud resources are exposed to the internet? Show the 5 most important with resource type, cloud account, Wiz Explorer link, exposure path, and what an attacker could reach.
   ```
3. **Rapid CVE / Threat Center impact (`wiz-threat-impact`):**
   ```text
   Use wiz-threat-impact to check whether our Wiz tenant is affected by CVE-2021-23337 (or any recent critical Wiz Threat Center advisory). Show affected workloads with Wiz links and summary counts.
   ```
4. **Developer handoff brief (M365 + Wiz Green Agent):**
   ```text
   Find an open critical or high Wiz issue that has a Green Agent remediation plan, and draft a concise engineering handoff brief with the Wiz Issue and Explorer links, attack path, exact target files/steps, and rollback plan.
   ```
5. **Post-deploy & PR verification (`wiz-verify-fix`):**
   ```text
   Use wiz-verify-fix to check whether Wiz CI/CD PR scans and post-deploy Wiz issue status confirm that issue <ISSUE_ID> is resolved.
   ```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Upload fails with schema or duplicate app error | Increment `--version` (for example `--version 1.0.1`) if updating an existing plugin, or pass a new `--id <GUID>` if another app already uses the default GUID. |
| Cowork asks to confirm Wiz tool calls | Expected when MCP tools lack `readOnlyHint: true`. Confirming a call never makes a write tool allowed — `?toolset=core` exposes zero write tools and the skills stay read-only. |
| Connector fails to sign in via DCR | Confirm Wiz MCP is enabled in Wiz (**Settings > AI Features & Tokens**) for the target tenant (member tenants need `--url https://mcp.app.wiz.io/tenant/<TENANT_ID>?toolset=core`). If your M365 tenant blocks DCR, switch to `--oauth-reference-id` (`OAuthPluginVault`). |
| Skills uploaded directly to OneDrive `/Documents/Cowork/skills/` can't query Wiz | OneDrive-only skills have no MCP connector; upload the `.zip` plugin instead so both `agentSkills` and `agentConnectors` load together. |

## Sources

- Build plugins for Copilot Cowork: <https://learn.microsoft.com/en-us/microsoft-365/copilot/cowork/cowork-plugin-development>
- Manage plugins for Copilot Cowork: <https://learn.microsoft.com/en-us/microsoft-365/copilot/cowork/cowork-manage-plugins>
- Copilot Cowork FAQ: <https://learn.microsoft.com/en-us/microsoft-365/copilot/cowork/cowork-faq>
- Dynamic Client Registration for Microsoft 365 Copilot: <https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/plugin-authentication-dynamic-client-registration>
- Microsoft Teams Unified App Manifest v1.29 schema: <https://developer.microsoft.com/json-schemas/teams/v1.29/MicrosoftTeams.schema.json>
