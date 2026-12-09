# Wiz + Claude Code workshop

Ask Claude Code about your Wiz tenant through the **Wiz MCP Server** (including
**Green Agent** remediation plans), and scan, fix, and verify code with the
**Wiz CLI** (`wizcli`). Four hands-on use cases plus a WizOS bonus, about an
hour in total.

Everything Wiz-side is **read-only**: Claude reads from Wiz and changes only
files in this repo after you confirm.

## What's in this repo

| Path | What |
| --- | --- |
| `.mcp.json` | Connects Claude Code to the Wiz MCP Server (`https://mcp.app.wiz.io/?toolset=core`), signing in with your own Wiz login (OAuth). No secrets. |
| `CLAUDE.md` | Shared rules: read-only Wiz, actionable Green Agent detail, click-tested Wiz Issue + Explorer links, `--no-publish` for `wizcli`. |
| `.claude/skills/wiz-triage-issues` | Tenant-wide actionable issue triage with attack paths, direct links, and **Green Agent remediation plans**. |
| `.claude/skills/wiz-code-to-cloud` | Trace repos or cloud workloads to internet exposure, workload identities, effective permissions, and sensitive data. |
| `.claude/skills/wiz-threat-impact` | Check tenant and local repo impact for a CVE, Threat Center advisory, or supply-chain attack. |
| `.claude/skills/wiz-remediate` | Green Agent repo remediation (`remediation_skill`), with a local `wizcli` fallback for unconnected repos like `sample-app/`. |
| `.claude/skills/wiz-verify-fix` | Verify a fix across local `wizcli` before/after scans, PR CI/CD scans, and post-deploy Wiz status. |
| `.claude/skills/wizos-migrate` | Migrate Dockerfiles to WizOS hardened base images. |
| `sample-app/` | A small **synthetic** app with planted findings (lodash CVEs, Terraform misconfigs, Dockerfile) to scan and fix. See [sample-app/README.md](sample-app/README.md). |
| `examples/git-hooks/` | Opt-in reference `wizcli` `pre-commit` / `pre-push` hook scripts (not active during the workshop). See [examples/git-hooks/README.md](examples/git-hooks/README.md). |

The five repo-workflow skills are adapted for Claude Code from Wiz's official
coding-agent plugin ([wiz-sec-public/wiz-codex-plugin](https://github.com/wiz-sec-public/wiz-codex-plugin),
Apache-2.0 — see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)).

## Before the workshop (attendees)

Install these on your Windows laptop:

1. **Git for Windows**: <https://git-scm.com/downloads/win>. Claude Code runs
   its shell commands through Git Bash, which comes with it.
2. **Claude Code for Windows**: follow <https://code.claude.com/docs/en/setup>.
   In PowerShell, check with `claude --version`.
3. **wizcli for Windows** (64-bit). Official download URL from Wiz Docs
   (*Set Up Wiz CLI for Local Scans*):
   <https://downloads.wiz.io/v1/wizcli/latest/wizcli-windows-amd64.exe>.
   To install it in PowerShell:

   ```powershell
   $dir = "$env:LOCALAPPDATA\wizcli"
   New-Item -ItemType Directory -Force $dir | Out-Null
   Invoke-WebRequest https://downloads.wiz.io/v1/wizcli/latest/wizcli-windows-amd64.exe -OutFile "$dir\wizcli.exe"
   $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
   [Environment]::SetEnvironmentVariable('Path', "$userPath;$dir", 'User')
   ```

   Open a **new** terminal and run `wizcli version`.
4. **Node.js LTS** (only for use case 4): <https://nodejs.org>. Check with `npm --version`.
5. A **Wiz user** on the workshop tenant. Make sure you can sign in to the Wiz
   console in your browser.

### For the Wiz tenant admin (send this ahead)

- [ ] Turn on **Wiz MCP**: Settings > AI Features & Tokens. It's set per
      tenant; turning it on in a Tenant Manager doesn't cover member tenants.
- [ ] Every attendee has a Wiz user that can see issues and cloud inventory.
      A read-only role is best for Wiz MCP; if attendees use
      `wizcli auth --use-device-code`, their role also needs
      `create:security_scans` (included in Wiz's built-in **Developer** role).
- [ ] `wizcli` sign-in: create a **Wiz CLI deployment** (Settings > Deployments)
      and share how attendees authenticate, **or** confirm attendees can use
      `wizcli auth --use-device-code` (needs the Wiz Code add-on).
- [ ] If attendees are on a member tenant, send the tenant ID; `.mcp.json`
      then needs `https://mcp.app.wiz.io/tenant/<TENANT_ID>?toolset=core`.
- [ ] Corporate network: allow `mcp.app.wiz.io`, `downloads.wiz.io`,
      `*.app.wiz.io` (for `wizcli` auth/API/results), and your Wiz login pages.

## Connect (10 minutes)

In PowerShell:

```powershell
git clone https://github.com/adilio/claude-mcp.git
cd claude-mcp
claude
```

1. If Claude Code asks whether to trust this folder or use the `wiz` MCP
   server from `.mcp.json`, approve.
2. Type `/mcp`, select **wiz**, choose **Authenticate**. Your browser opens:
   sign in to Wiz and approve. Back in Claude Code, `wiz` shows as connected.
3. Sign `wizcli` in: `wizcli auth --use-device-code` (follow the link and code
   it prints), or use the method your admin gave you.

OAuth means you act as yourself, with your own Wiz role. No keys are stored on
your laptop.

On the Wiz consent screen, this workshop needs only **`read:all`**. Leave any
optional permissions (such as `create:penetration_test_findings`) **unticked**.
The `?toolset=core` endpoint exposes read-only tools only, what you can see is
capped by your Wiz role, and `CLAUDE.md` tells Claude to stay read-only.

## Use cases

Paste each prompt into Claude Code. Claude may ask to run commands or call Wiz
tools; read the request, then approve.

### 1. Actionable issues & Green Agent plans (`wiz-triage-issues`)

```text
Triage my top 5 critical open Wiz issues. For each one, include direct Wiz issue and resource links, why it matters, and the Green Agent remediation plan (or Wiz's remediation steps and exact fix commands if Green Agent hasn't analyzed it yet).
```

**Good result:** a priority summary table followed by an actionable card for
each issue — not just issue titles. Each card includes the Wiz Issue ID and
direct console link, the affected resource with a direct Wiz Explorer link
(plus cloud account and region), why it matters (exact CVEs/exploits, Red Agent
findings, or attack path), and either the **Green Agent verdict and recommended
remediation plan** (target repo/file URLs, exact steps, verification, and
rollback) or Wiz's structured remediation steps and owner suggestions if Green
Agent hasn't analyzed that issue yet.

If none of the top 5 have a Green Agent plan yet, run this follow-up to see a
live Green Agent code-to-cloud plan:

```text
Find an open critical or high Wiz issue that has a Green Agent remediation plan, and walk me through the attack path, exact target files or commands, and rollback steps.
```

### 2. Internet exposure & blast radius (`wiz-code-to-cloud`)

```text
Which of my cloud resources are exposed to the internet? Show the 5 most important, with resource type, cloud account, Wiz ID and Explorer link, exposure path, and what an attacker could reach.
```

**Good result:** a prioritized list of exposed resources with direct Wiz
Explorer links (and links to any open Wiz issues on them), the entry
point/port/source range, and what an attacker could reach through the workload
identity's effective permissions and reachable data. If your role can't see
something, Claude says so instead of guessing.

### 3. Rapid CVE & threat impact check (`wiz-threat-impact`)

```text
Use wiz-threat-impact to check whether our Wiz tenant or this local repo is affected by CVE-2021-23337. Show exact file paths locally and any exposed workloads in Wiz.
```

*(You can swap `CVE-2021-23337` for any recent CVE or Wiz Threat Center advisory
your team cares about.)*

**Good result:** Claude checks Wiz's vulnerability intelligence / Threat Center
for the CVE, reports any affected cloud workloads with Wiz links, **and**
checks the local checkout — finding `lodash 4.17.20` in both
`sample-app/services/api` and `sample-app/services/batch` with exact
`path:line` hits, while clearly noting the local repo isn't connected to Wiz.

### 4. Local scan, remediate & verify (`wiz-remediate` + `wiz-verify-fix`)

First, scan `sample-app/` locally without publishing to Wiz:

```text
Scan sample-app with wizcli (--no-publish) and explain the findings, most serious first.
```

**Good result:** Claude runs `wizcli scan dir sample-app --no-publish --by-policy-hits DISABLED`
and explains:

- **Vulnerable libraries:** `lodash 4.17.20` in both `services/api` and
  `services/batch`, with CVE-2021-23337 (HIGH, public exploit) and
  CVE-2026-4800 (HIGH, fixed in 4.18.0) among others — counted as two separate
  findings, one per service.
- **IaC:** `sample-app/infra/main.tf` has an S3 bucket open to public write
  (CRITICAL) and a security group open to the internet on ports 22 and 80
  (HIGH).
- **Code (SAST) / Secrets:** `services/api/src/server.js` has a planted command
  injection (reported only if your tenant has Wiz Code SAST) and
  `services/api/src/config.js` has an inert fake key. If `wizcli` returns no
  SAST results, Claude notes the gap instead of calling the code clean.

Next, fix the vulnerable dependency and verify the fix:

```text
Use wiz-remediate to fix the vulnerable lodash dependency across sample-app, run the tests, and use wiz-verify-fix to confirm with a local rescan.
```

**Good result:** `wiz-remediate` checks Wiz, notes `sample-app/` isn't
connected to your tenant, and switches to its local `wizcli` fallback. After
you confirm, it upgrades `lodash` to 4.18.x in both `services/api` and
`services/batch` (`package.json` and `package-lock.json`), runs the tests, and
confirms with a before/after `wizcli --no-publish` rescan (`wiz-verify-fix`)
that the `lodash` findings are gone locally. Claude states this is a **local
result** — Wiz updates only after a change is merged and scanned there.

This **changes files in `sample-app`**. When Claude offers to commit, say no.
To reset afterwards:

```powershell
git checkout -- sample-app
```

### Bonus: WizOS migration (`wizos-migrate`) & your own repos

Want to try one more skill on `sample-app/`?

```text
Use wizos-migrate to check how sample-app/services/api/Dockerfile can migrate to a WizOS hardened base image.
```

After the workshop, drop `.mcp.json` and `.claude/skills/` into **any repo
connected to Wiz** to unlock full connected-repo Green Agent remediation
(`wiz-remediate`), code-to-cloud mapping (`wiz-code-to-cloud`), advisory triage
(`wiz-threat-impact`), and 3-way PR/production verification (`wiz-verify-fix`).

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser sign-in loops, or `/mcp` still shows `wiz` as "needs sign-in" | Finish the sign-in in the browser tab that opened, then run `/mcp` > wiz > **Authenticate** again. Still stuck: close other Wiz tabs, quit and restart `claude`, and authenticate again. Check that you're signing in to the right tenant. Don't choose "Disable in this project". |
| `wiz` connects but has no tools, or every call is refused | The Wiz MCP toggle is probably off for your tenant (Settings > AI Features & Tokens). Ask the tenant admin. |
| Claude says no Wiz tools are available | Run `/mcp`. If `wiz` isn't listed, start `claude` from the `claude-mcp` folder so it reads `.mcp.json`. |
| `wizcli: command not found` | Open a new terminal after installing, and restart Claude Code; it reads PATH when it starts. Check `where.exe wizcli` in PowerShell. |
| Windows SmartScreen or Defender blocks `wizcli.exe` | Right-click `wizcli.exe` > Properties > **Unblock**, or choose "More info" > "Run anyway" if your policy allows. If IT policy blocks it, use the facilitator's screen for use case 4. |
| Corporate proxy: downloads, sign-in, or scans time out | Set the proxy for the session before starting `claude`: `$env:HTTPS_PROXY = 'http://proxy.example:8080'`. A TLS-inspecting proxy may need its root certificate trusted. Ask IT for the right values. |
| `wizcli` exit code 3 | `wizcli` isn't signed in. Run `wizcli auth --use-device-code` again. |

## Appendix: local `wizcli` Git hooks (reference)

Not used during the workshop — included as a future-state reference for teams
wanting deterministic local checks across **Windows** (Git Bash) and **macOS**
(complementing Wiz IDE Extension on save, Wiz Dev Companion on macOS, and PR
scanning as the authoritative gate). See
[examples/git-hooks/README.md](examples/git-hooks/README.md) for opt-in
`wiz-precommit.sh` (staged index blobs), `wiz-prepush.sh` (full repo), and a
`.pre-commit-config.yaml` template.

## Appendix: service-account sign-in

For headless or unattended use instead of OAuth. Not needed in the room.

1. A Wiz admin creates a **Wiz MCP Integration** (Settings > Integrations)
   with `read:*` scopes only (include `read:comments` for `get_issue` and
   `read:vulnerabilities` + `read:resources` for remediation strategies). It is
   a different service account from the Wiz CLI deployment `wizcli` uses; don't
   mix them.
2. Set the credentials in the PowerShell session that starts Claude Code. Never
   put them in a file in this repo:

   ```powershell
   $env:WIZ_MCP_CLIENT_ID = '<client id>'
   $env:WIZ_MCP_CLIENT_SECRET = '<client secret>'
   $env:WIZ_MCP_DATA_CENTER = '<data center, e.g. eu3>'   # Tenant Info > Data Centers and Regions
   claude
   ```

3. Replace `.mcp.json` with this variant. It holds only variable references:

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

If any of the three headers is missing or wrong, Wiz **silently falls back to
OAuth**, so a browser sign-in appearing means the service account isn't being
used.

If you started `claude` with the OAuth `.mcp.json` before switching, Claude
Code remembers that `wiz` needed sign-in and skips it, even with working
headers (`/mcp` shows "needs sign-in"). Remove the `wiz` entry from
`%USERPROFILE%\.claude\mcp-needs-auth-cache.json` (it holds only server names
and timestamps) and restart `claude`.

For `wizcli`, a Wiz CLI deployment (Settings > Deployments) gives you
`WIZ_CLIENT_ID` and `WIZ_CLIENT_SECRET`; set them the same way and `wizcli`
reads them itself.
