# Wiz + Claude Code (and Copilot Cowork) Workshop

Ask **Claude Code** (or **Microsoft 365 Copilot Cowork**) about your live Wiz
tenant through the **Wiz MCP Server** (including **Green Agent** remediation
plans), and scan, fix, and verify local code with the **Wiz CLI** (`wizcli`).

> 🔒 **Read-only on Wiz:** `.mcp.json` connects to `https://mcp.app.wiz.io/?toolset=core`
> (read-only tools only, zero write tools). Claude reads from Wiz and only edits
> local files in this repo after you confirm.

**Jump to:**
[How It Works](#how-the-pieces-fit-together) ·
[Prerequisites](#before-the-workshop-attendees) ·
[Connect](#connect-10-minutes) ·
[Hands-On Labs](#hands-on-labs-about-45-minutes) ·
[Copilot Cowork](#microsoft-365-copilot-cowork) ·
[Troubleshooting](#troubleshooting)

---

## How the pieces fit together

| Layer | What you type / use | What it does |
| --- | --- | --- |
| **Wiz MCP Server** (`.mcp.json`) | `/mcp` inside Claude Code | Connects to `https://mcp.app.wiz.io/?toolset=core` (~40 read-only Wiz tools) via your own Wiz OAuth login. |
| **6 Wiz Skills** (`.claude/skills/`) | Plain English prompts or `/wiz-...` | Guided workflows that call the right Wiz MCP tools (and `wizcli` locally) and format color-coded cards with direct Wiz links. |
| **Wiz CLI** (`wizcli`) | Run automatically by Claude (with `--no-publish`) | Scans local code in `sample-app/` before/after fixes without publishing results to the Wiz portal. |
| **Copilot Cowork** (`cowork/`) | `cowork/build_plugin.py` | Packages the same 6 skills + read-only Wiz MCP connector into a `.zip` plugin for Microsoft 365 Copilot Cowork. |

### What's in this repo

| Path | Purpose |
| --- | --- |
| [`.mcp.json`](.mcp.json) | Registers the read-only `wiz` MCP server (`?toolset=core`, OAuth). No secrets. |
| [`CLAUDE.md`](CLAUDE.md) | Shared rules: read-only Wiz, Green Agent detail, click-tested Wiz links, `--no-publish`, and color-coded terminal formatting. |
| [`.claude/skills/wiz-triage-issues`](.claude/skills/wiz-triage-issues/SKILL.md) | **Lab 1:** Tenant-wide issue triage cards with attack paths, direct links, and **Green Agent remediation plans**. |
| [`.claude/skills/wiz-code-to-cloud`](.claude/skills/wiz-code-to-cloud/SKILL.md) | **Lab 2:** Trace repos or workloads to internet exposure, identities, effective permissions, and blast radius. |
| [`.claude/skills/wiz-threat-impact`](.claude/skills/wiz-threat-impact/SKILL.md) | **Lab 3:** Check tenant and local repo impact for a CVE, Wiz Threat Center advisory, or supply-chain attack. |
| [`.claude/skills/wiz-remediate`](.claude/skills/wiz-remediate/SKILL.md) | **Lab 4 (fix):** Green Agent repo remediation (`remediation_skill`), with a local `wizcli` fallback for `sample-app/`. |
| [`.claude/skills/wiz-verify-fix`](.claude/skills/wiz-verify-fix/SKILL.md) | **Lab 4 (verify):** 3-way verification scorecard across local `wizcli`, PR CI/CD scans, and post-deploy Wiz status. |
| [`.claude/skills/wizos-migrate`](.claude/skills/wizos-migrate/SKILL.md) | **Bonus:** Migrate Dockerfiles to WizOS hardened base images. |
| [`sample-app/`](sample-app/README.md) | Synthetic app with planted findings (`lodash` CVEs, Terraform misconfigs, Dockerfile) to scan and fix safely. |
| [`cowork/`](cowork/README.md) | Microsoft 365 Copilot Cowork plugin packager (`Unified App Manifest v1.29`) + offline test suite (`tests/cowork-plugin.sh`). |
| [`examples/git-hooks/`](examples/git-hooks/README.md) | Opt-in reference `wizcli` `pre-commit` / `pre-push` hook scripts for teams after the workshop. |

*(The five repo-workflow skills are adapted from Wiz's official coding-agent
plugin, [wiz-sec-public/wiz-codex-plugin](https://github.com/wiz-sec-public/wiz-codex-plugin),
Apache-2.0 — see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).)*

---

## Before the workshop (attendees)

Install these on your Windows laptop ahead of time:

1. **Windows Terminal** (recommended for crisp color badges and Unicode arrows)
   + **Git for Windows**: <https://git-scm.com/downloads/win> *(provides Git Bash, which Claude Code uses for shell commands)*.
2. **Claude Code for Windows**: <https://code.claude.com/docs/en/setup>.
   Verify in PowerShell: `claude --version`.
3. **`wizcli` for Windows** (64-bit) — official download URL from Wiz Docs (*Set Up Wiz CLI for Local Scans*):
   <https://downloads.wiz.io/v1/wizcli/latest/wizcli-windows-amd64.exe>

   ```powershell
   $dir = "$env:LOCALAPPDATA\wizcli"
   New-Item -ItemType Directory -Force $dir | Out-Null
   Invoke-WebRequest https://downloads.wiz.io/v1/wizcli/latest/wizcli-windows-amd64.exe -OutFile "$dir\wizcli.exe"
   $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
   [Environment]::SetEnvironmentVariable('Path', "$userPath;$dir", 'User')
   ```

   Open a **new** terminal and verify: `wizcli version`.
4. **Node.js LTS** *(only needed for Lab 4)*: <https://nodejs.org>. Verify: `npm --version`.
5. **Wiz user account** on the workshop tenant (confirm you can sign in to the Wiz console in your browser).

### For the Wiz tenant admin (send ahead of time)

- [ ] Enable **Wiz MCP** at **Settings > AI Features & Tokens** on the workshop tenant *(enabling it on a Tenant Manager does not cover member tenants)*.
- [ ] Give every attendee a Wiz user who can view issues and cloud inventory. A **read-only role** is best for Wiz MCP; if attendees use `wizcli auth --use-device-code`, their role also needs `create:security_scans` *(included in Wiz's built-in **Developer** role)*.
- [ ] Set up **`wizcli` sign-in**: create a **Wiz CLI deployment** (**Settings > Deployments**) and share auth instructions, **or** confirm attendees can use `wizcli auth --use-device-code` *(requires the Wiz Code add-on)*.
- [ ] **Member tenants:** share the tenant ID so attendees can update `.mcp.json` to `https://mcp.app.wiz.io/tenant/<TENANT_ID>?toolset=core`.
- [ ] **Corporate network:** allow `mcp.app.wiz.io`, `downloads.wiz.io`, `*.app.wiz.io`, and your Wiz SSO login pages.

---

## Connect (10 minutes)

In PowerShell (or macOS Terminal):

```powershell
git clone https://github.com/adilio/claude-mcp.git
cd claude-mcp
claude
```

1. **Approve the repo & MCP server:** if Claude Code asks to trust this folder
   or enable the `wiz` MCP server from `.mcp.json`, approve.
2. **Sign in to Wiz MCP:** type `/mcp` → select **wiz** → choose **Authenticate**.
   Sign in via your browser, then return to Claude Code (`wiz` shows connected).
   > ⚠️ **Consent screen:** Approve **`read:all`** only. Leave optional
   > permissions such as `create:penetration_test_findings` **unticked**.
3. **Sign in to `wizcli`:** run `wizcli auth --use-device-code` (follow the
   printed link and code), or use the credentials your admin provided.
4. **Optional terminal polish:** inside Claude Code, run `/theme` to pick a
   high-contrast theme for your terminal, or `/color blue` for a Wiz-blue prompt bar.

OAuth means you act as yourself with your own Wiz role — no API keys are stored
on your laptop.

---

## Hands-on labs (about 45 minutes)

Paste each prompt into Claude Code. Read any tool/command approval prompts
before accepting.

---

### Lab 1 · Actionable issues & Green Agent plans (`wiz-triage-issues`) · *10 min*

```text
Triage my top 5 critical open Wiz issues. For each one, include direct Wiz issue and resource links, why it matters, and the Green Agent remediation plan (or Wiz's remediation steps and exact fix commands if Green Agent hasn't analyzed it yet).
```

**What you should see:**
- A compact severity-coded summary table (`🔴 CRITICAL`, resource, cloud, plan type, link).
- Actionable issue cards separated by dividers, each with:
  - Clickable **Wiz Issue** and **Wiz Explorer** links
  - Visual attack-path chain and root cause (CVEs/exploits, Red Agent findings, exposure)
  - **🤖 Green Agent remediation plan** (verdict, target repo/file URLs, exact commands, verification, rollback) — or structured Wiz remediation steps + suggested owner if Green Agent hasn't analyzed it yet.

*If none of your top 5 have a Green Agent plan yet, run this follow-up:*

```text
Find an open critical or high Wiz issue that has a Green Agent remediation plan, and walk me through the attack path, exact target files or commands, and rollback steps.
```

---

### Lab 2 · Internet exposure & blast radius (`wiz-code-to-cloud`) · *8 min*

```text
Which of my cloud resources are exposed to the internet? Show the 5 most important, with resource type, cloud account, Wiz ID and Explorer link, exposure path, and what an attacker could reach.
```

**What you should see:**
- A prioritized summary table + workload cards with direct **Wiz Explorer** links.
- Visual blast-radius chains (`🌐 Internet ──▶ 📦 Workload ──▶ 🔑 Identity ──▶ 🗄️ Reachable Data`) naming entry point, port, source range, workload identity, and effective permissions.
- Honest **Gaps** callout if your Wiz role cannot view a specific permission or data finding.

---

### Lab 3 · Rapid CVE & threat impact check (`wiz-threat-impact`) · *7 min*

```text
Use wiz-threat-impact to check whether our Wiz tenant or this local repo is affected by CVE-2021-23337. Show exact file paths locally and any exposed workloads in Wiz.
```

*(Swap `CVE-2021-23337` for any recent CVE or Wiz Threat Center advisory you care about.)*

**What you should see:**
- A top-level **Cloud vs. Local impact verdict** (`🔴 AFFECTED` / `✅ Not detected`).
- Any affected cloud workloads in your Wiz tenant with direct links.
- Exact local `path:line` hits for `lodash 4.17.20` in both `sample-app/services/api` and `sample-app/services/batch`, clearly noting `sample-app/` is not connected to Wiz.

---

### Lab 4 · Local scan, remediate & verify (`wiz-remediate` + `wiz-verify-fix`) · *13 min*

**Step 1 — Scan `sample-app/` locally (without publishing to Wiz):**

```text
Scan sample-app with wizcli (--no-publish) and explain the findings, most serious first.
```

**What you should see:** Claude runs `wizcli scan dir sample-app --no-publish --by-policy-hits DISABLED` and explains:
- **Vulnerable libraries:** `lodash 4.17.20` in both `services/api` and `services/batch` (`CVE-2021-23337` HIGH with public exploit, `CVE-2026-4800` HIGH fixed in `4.18.0`, and others) — counted as **two separate findings**.
- **IaC (`sample-app/infra/main.tf`):** `🔴 CRITICAL` public-write S3 bucket + `🟠 HIGH` security group open to `0.0.0.0/0` on ports 22 and 80.
- **SAST / Secrets:** planted command injection (`services/api/src/server.js`, reported only if your tenant has Wiz Code SAST) and inert fake key (`services/api/src/config.js`). Missing SAST results are reported as a **gap**, never called "clean".

**Step 2 — Fix the vulnerable dependency and verify:**

```text
Use wiz-remediate to fix the vulnerable lodash dependency across sample-app, run the tests, and use wiz-verify-fix to confirm with a local rescan.
```

**What you should see:**
- `wiz-remediate` notes `sample-app/` isn't connected to Wiz and switches to its local `wizcli` fallback.
- After you confirm, it upgrades `lodash` to `4.18.x` in both `services/api` and `services/batch`, runs the unit tests, and displays a **3-check verification scorecard** (`wiz-verify-fix`) proving the local before/after rescan is clean (while noting Wiz updates only after merge and cloud scan).

> 💡 **When Claude offers to commit, say no.** Reset `sample-app/` afterward:
> ```powershell
> git checkout -- sample-app
> ```

---

### Bonus · WizOS migration (`wizos-migrate`) & your own repos

```text
Use wizos-migrate to check how sample-app/services/api/Dockerfile can migrate to a WizOS hardened base image.
```

After the workshop, drop `.mcp.json` and `.claude/skills/` into **any repo
connected to Wiz** to unlock full connected-repo Green Agent remediation
(`wiz-remediate`), code-to-cloud mapping (`wiz-code-to-cloud`), advisory triage
(`wiz-threat-impact`), and 3-way PR/production verification (`wiz-verify-fix`).

---

## Microsoft 365 Copilot Cowork

Want to run the Wiz MCP workflows inside **Microsoft 365 Copilot Cowork**
(no local repo or `wizcli` required)? Build the ready-to-upload plugin `.zip`
using Python 3.8+ (standard library only):

```powershell
# Windows (PowerShell)
python cowork\build_plugin.py `
  --privacy-url https://contoso.example/privacy `
  --terms-url https://contoso.example/terms
```

```bash
# macOS / Linux
python3 cowork/build_plugin.py \
  --privacy-url https://contoso.example/privacy \
  --terms-url https://contoso.example/terms
```

This builds `wiz-claude-mcp-cowork.zip` using the **Microsoft Teams Unified App
Manifest `v1.29`**, the read-only `wiz` MCP connector (`?toolset=core`, OAuth via
Dynamic Client Registration or `--oauth-reference-id`), and all six Wiz skills
enriched with `CLAUDE.md` rules and Cowork runtime notes. Upload it via
**Cowork > Plugins > Add > Upload** (personal testing) or the **Microsoft 365
admin center** (org-wide).

See [cowork/README.md](cowork/README.md) for the full Cowork skill matrix,
member-tenant & `OAuthPluginVault` options, and Cowork-ready prompts.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser sign-in loops, or `/mcp` stays on "needs sign-in" | Complete sign-in in the opened tab, then run `/mcp` → `wiz` → **Authenticate** again. Still stuck: close other Wiz tabs, restart `claude`, and verify you're signing into the right tenant. Don't choose "Disable in this project". |
| `wiz` connects but has no tools, or calls are refused | The **Wiz MCP** toggle is likely off for that tenant (**Settings > AI Features & Tokens**). Ask the tenant admin. |
| Claude says no Wiz tools are available | Run `/mcp`. If `wiz` isn't listed, make sure you launched `claude` from inside the `claude-mcp` folder so it loads `.mcp.json`. |
| `wizcli: command not found` | Open a **new** terminal after installing and restart Claude Code. Check `where.exe wizcli` in PowerShell. |
| Windows SmartScreen / Defender blocks `wizcli.exe` | Right-click `wizcli.exe` → **Properties** → **Unblock**, or choose **More info** → **Run anyway** if policy permits. Otherwise follow on the facilitator's screen for Lab 4. |
| Corporate proxy causes timeouts | Set `$env:HTTPS_PROXY = 'http://proxy.example:8080'` before starting `claude`. TLS-inspecting proxies may also require trusting the corporate root cert. |
| `wizcli` exits with code `3` | `wizcli` isn't signed in. Re-run `wizcli auth --use-device-code`. |
| Terminal emojis or borders look garbled on Windows | Use **Windows Terminal** (UTF-8) instead of legacy `cmd.exe`, and try `/theme` inside Claude Code. |

---

## Appendix A · Local `wizcli` Git hooks (reference)

Not active during the workshop — included as a future-state reference for teams
wanting deterministic local checks across **Windows** (Git Bash) and **macOS**
(complementing Wiz IDE Extension on save, Wiz Dev Companion on macOS, and PR
scanning as the authoritative gate). See
[examples/git-hooks/README.md](examples/git-hooks/README.md) for opt-in
`wiz-precommit.sh` (staged index blobs), `wiz-prepush.sh` (full repo), and a
`.pre-commit-config.yaml` template.

---

## Appendix B · Service-account sign-in (headless / automation)

For headless or unattended runs instead of OAuth *(not needed for attendees)*.

1. A Wiz admin creates a **Wiz MCP Integration** (**Settings > Integrations**)
   with `read:*` scopes only (include `read:comments` for `get_issue` and
   `read:vulnerabilities` + `read:resources` for remediation strategies). Keep
   it separate from your **Wiz CLI deployment** service account.
2. Export credentials in the shell that starts Claude Code *(never commit them
   into this repo)*:

   ```powershell
   $env:WIZ_MCP_CLIENT_ID = '<client id>'
   $env:WIZ_MCP_CLIENT_SECRET = '<client secret>'
   $env:WIZ_MCP_DATA_CENTER = '<data center, e.g. eu3>'   # Tenant Info > Data Centers and Regions
   claude
   ```

3. Use this `.mcp.json` variant (environment variable references only):

   ```json
   {
     "mcpServers": {
       "wiz": {
         "type": "http",
         "url": "https://mcp.app.wiz.io/?toolset=core",
         "headers": {
           "Wiz-Client-Id": "${WIZ_MCP_CLIENT_ID}",
           "Wiz-Client-Secret": "${WIZ_MCP_CLIENT_SECRET}",
           "Wiz-DataCenter": "${WIZ_MCP_DATA_CENTER}"
         }
       }
     }
   }
   ```

> ⚠️ **Gotchas:**
> - If any of the three headers is missing or wrong, Wiz **silently falls back
>   to OAuth** — a browser login window popping up means the headers didn't take
>   effect.
> - If you previously ran `claude` with OAuth `.mcp.json`, Claude Code caches
>   `wiz` as needing sign-in and ignores service-account headers. Remove the
>   `wiz` key from `%USERPROFILE%\.claude\mcp-needs-auth-cache.json`
>   (or `~/.claude/mcp-needs-auth-cache.json` on macOS/Linux) and restart.

For `wizcli`, set `WIZ_CLIENT_ID` and `WIZ_CLIENT_SECRET` from a **Wiz CLI
deployment** (**Settings > Deployments**) in the same shell.
