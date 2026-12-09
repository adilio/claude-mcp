# Wiz + Claude Code workshop

Ask Claude Code about your Wiz tenant through the **Wiz MCP Server**, and scan
and fix code with the **Wiz CLI** (`wizcli`). Four short use cases, about an
hour in total.

Everything Wiz-side is **read-only**: Claude reads from Wiz and changes only
files in this repo.

## What's in this repo

| Path | What |
| --- | --- |
| `.mcp.json` | Connects Claude Code to the Wiz MCP Server (`https://mcp.app.wiz.io`), signing in with your own Wiz login (OAuth). No secrets. |
| `CLAUDE.md` | Rules Claude follows here: read-only Wiz, discover tools first, always give IDs and links. |
| `.claude/skills/wiz-core` | How Claude should use the Wiz MCP Server. |
| `.claude/skills/wiz-fix-findings` | Scan with wizcli, rank the findings, fix them, rescan. |
| `sample-app/` | A small **synthetic** app with planted findings to scan and fix. See [sample-app/README.md](sample-app/README.md). |

## Before the workshop (attendees)

Install these on your Windows laptop:

1. **Git for Windows**: <https://git-scm.com/downloads/win>. Claude Code runs
   its shell commands through Git Bash, which comes with it.
2. **Claude Code for Windows**: follow <https://code.claude.com/docs/en/setup>.
   In PowerShell, check with `claude --version`.
3. **wizcli for Windows** (64-bit). The current download is
   <https://downloads.wiz.io/v1/wizcli/latest/wizcli-windows-amd64.exe>; your
   Wiz docs (Wiz CLI > Install) have the official steps. One way to install it
   in PowerShell:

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
      A read-only role is enough, and best.
- [ ] wizcli sign-in: create a **Wiz CLI deployment** (Settings > Deployments)
      and share how attendees authenticate, **or** confirm attendees can use
      `wizcli auth --use-device-code` (needs the Wiz Code add-on).
- [ ] If attendees are on a member tenant, send the tenant ID; `.mcp.json`
      then needs `https://mcp.app.wiz.io/tenant/<TENANT_ID>`.
- [ ] Corporate network: allow `mcp.app.wiz.io`, `downloads.wiz.io` and your
      Wiz login pages.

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
3. Sign wizcli in: `wizcli auth --use-device-code` (follow the link and code it
   prints), or use the method your admin gave you.

OAuth means you act as yourself, with your own Wiz role. No keys are stored on
your laptop.

The Wiz consent screen asks for `read:all` and also
`create:penetration_test_findings`. Wiz requests that second permission for
every MCP sign-in; it's for importing pentest reports, and this workshop never
uses it. What you can actually do is capped by your Wiz role, and `CLAUDE.md`
tells Claude to make read-only calls only.

## Use cases

Paste each prompt into Claude Code. Claude may ask to run commands or call Wiz
tools; read the request, then approve.

### 1. Wiz MCP: top issues

```text
What are my top 5 critical open Wiz issues? Include IDs and links.
```

**Good result:** up to five issues, each with its name, severity, status
(open), the affected resource, the Wiz issue ID and a console link. You'll see
Claude call `discover` first, then `execute`. If there are fewer than five
critical issues, it says so rather than padding the list.

### 2. Wiz MCP: internet exposure

```text
Which of my cloud resources are exposed to the internet? Show the 5 most important, with resource type, cloud account, Wiz ID and console link, and say why each one matters.
```

**Good result:** a short table of exposed resources with IDs (links where
Claude can build them), and a line on why each one matters (for example an open port, or a known
vulnerability). If your role can't see something, Claude says so instead of
guessing.

### 3. wizcli: scan the sample app

```text
Scan sample-app with wizcli and explain the findings, most serious first.
```

**Good result:** Claude runs `wizcli scan dir` on `sample-app` with
`--no-publish` (nothing goes to the Wiz portal) and explains:

- **Vulnerable libraries:** lodash 4.17.20 in both `services/api` and
  `services/batch`, with CVE-2021-23337 (HIGH, public exploit) among others.
  These count as two separate findings, one per service.
- **IaC:** `sample-app/infra/main.tf` has an S3 bucket open to the public
  (CRITICAL) and a security group open to the internet on ports 22 and 80
  (HIGH).
- **Code (SAST):** a command injection in `services/api/src/server.js`, but
  only if your tenant has Wiz Code SAST. If wizcli reports no SAST results,
  Claude should say SAST didn't run, not that the code is clean.
- The fake `PAYMENTS_API_KEY` in `services/api/src/config.js` may not be
  flagged by wizcli. Claude may still point it out when it reads the code.

### 4. Both: fix the vulnerable dependency

```text
Use wiz-fix-findings to fix the vulnerable dependency in sample-app and rescan to confirm.
```

**Good result:** Claude says which mode it's in (Wiz MCP and wizcli
available) and checks Wiz for matching findings. There won't be any, because
`sample-app` isn't connected to your tenant, so Claude marks the findings
"unmatched" instead of inventing cloud context. It then upgrades lodash to the latest
4.x (4.18 or later, since one of the CVEs is fixed only in 4.18.0) in each
service's `package.json` and `package-lock.json`, runs the tests and rescans.
The lodash findings are gone from the rescan. Claude says this is a local
result: Wiz updates only after the change is merged and scanned there.

This **changes files in `sample-app`**. When Claude offers to commit, say no.
To reset afterwards:

```powershell
git checkout -- sample-app
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser sign-in loops, or `/mcp` still shows `wiz` as "needs sign-in" | Finish the sign-in in the browser tab that opened, then run `/mcp` > wiz > **Authenticate** again. Still stuck: close other Wiz tabs, quit and restart `claude`, and authenticate again. Check that you're signing in to the right tenant. Don't choose "Disable in this project". |
| `wiz` connects but has no tools, or every call is refused | The Wiz MCP toggle is probably off for your tenant (Settings > AI Features & Tokens). Ask the tenant admin. |
| Claude says no Wiz tools are available | Run `/mcp`. If `wiz` isn't listed, start `claude` from the `claude-mcp` folder so it reads `.mcp.json`. |
| `wizcli: command not found` | Open a new terminal after installing, and restart Claude Code; it reads PATH when it starts. Check `where.exe wizcli` in PowerShell. |
| Windows SmartScreen or Defender blocks `wizcli.exe` | Right-click `wizcli.exe` > Properties > **Unblock**, or choose "More info" > "Run anyway" if your policy allows. If IT policy blocks it, use the facilitator's screen for use cases 3 and 4. |
| Corporate proxy: downloads, sign-in or scans time out | Set the proxy for the session before starting `claude`: `$env:HTTPS_PROXY = 'http://proxy.example:8080'`. A TLS-inspecting proxy may need its root certificate trusted. Ask IT for the right values. |
| `wizcli` exit code 3 | wizcli isn't signed in. Run `wizcli auth --use-device-code` again. |

## Appendix: service-account sign-in

For headless or unattended use instead of OAuth. Not needed in the room.

1. A Wiz admin creates a **Wiz MCP Integration** (Settings > Integrations)
   with `read:*` scopes only. It is a different service account from the Wiz
   CLI deployment that wizcli uses; don't mix them.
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
         "url": "https://mcp.app.wiz.io",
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
`%USERPROFILE%\.claude\mcp-needs-auth-cache.json` (it holds only server
names and timestamps) and restart `claude`. `.claude/skills/wiz-core/scripts/check-mcp-auth.ps1 --auth service-account`
is meant to catch this before you start; it hasn't been tested on Windows yet.

For wizcli, a Wiz CLI deployment (Settings > Deployments) gives you
`WIZ_CLIENT_ID` and `WIZ_CLIENT_SECRET`; set them the same way and wizcli
reads them itself.
