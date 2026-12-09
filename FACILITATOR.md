# Facilitator notes

For the person running the workshop. Attendees only need README.md.

## The day before

Tenant:

- [ ] Wiz MCP toggle is on (Settings > AI Features & Tokens) for the tenant
      attendees will use. If it's a member tenant, the Tenant Manager toggle
      doesn't cover it, and `.mcp.json` needs `/tenant/<TENANT_ID>?toolset=core`.
- [ ] Every attendee has a Wiz user with a **read-only role**. With OAuth,
      Claude acts with the user's full role. Remind attendees to approve only
      `read:all` and leave optional permissions (like
      `create:penetration_test_findings`) unticked on the consent screen; a
      read-only role and `?toolset=core` add defense in depth.
- [ ] The tenant has at least five open critical issues (ideally at least one
      with a **Green Agent remediation plan**, check via
      `has_code_remediation=true`) and some internet-exposed resources, so use
      cases 1 and 2 show rich output. Run both prompts yourself on an
      attendee-level account.
- [ ] wizcli auth works for an attendee-level user: either a Wiz CLI
      deployment (Settings > Deployments) with a plan for handing out
      credentials, or `wizcli auth --use-device-code` (needs the Wiz Code
      add-on). Test the one you'll use.
- [ ] Decide whether you want SAST in use case 3. On the dev tenant, wizcli
      returned **no SAST results** for `sample-app` (see "Known scan results").
      If the workshop tenant has Wiz Code SAST, check that the command injection
      shows up; if not, tell the room up front.

Laptop (yours, and ideally one Windows test machine):

- [ ] Fresh clone on Windows, `claude`, `/mcp` > wiz > Authenticate, then all
      four prompts end to end.
- [ ] Download wizcli on a managed Windows machine to see whether SmartScreen
      or Defender blocks it.
- [ ] Have a screen-recording of all four use cases as a backup.
- [ ] Note: `git checkout -- sample-app` works only once the repo has a commit
      on GitHub.

## Run of show (about 60 minutes)

| Time | Block | Notes |
| --- | --- | --- |
| 0:00 | Intro (5 min) | What MCP is (`?toolset=core`), what wizcli is, why read-only. Show the repo tree: `.mcp.json`, `CLAUDE.md`, `.claude/skills/` (including Green Agent triage + Wiz's official repo skills), and `sample-app`. |
| 0:05 | Connect (10 min) | Clone, `claude`, `/mcp`, browser sign-in, `wizcli auth`. Tell the room to leave optional consent-screen permissions (like `create:penetration_test_findings`) unticked — only `read:all` is needed. Walk the room; this is where most problems show up. |
| 0:15 | Use case 1: actionable issues & Green Agent (10 min) | Point out that Claude doesn't stop at a title list: it calls `get_green_agent_analysis` (and fallback remediation/graph tools) to produce direct Wiz Issue + Explorer resource links, root cause, and step-by-step fix/rollback plans. If the top 5 lack Green Agent yet, run the follow-up prompt so the room sees a full Green Agent plan live. |
| 0:25 | Use case 2: exposure & blast radius (8 min) | Ask attendees to click one Explorer link into the console and note the workload identity / blast radius path. |
| 0:33 | Use case 3: wizcli scan (10 min) | `--no-publish`: scan stays local. Two lodash findings, one per service. IaC criticals. Explain SAST if missing. |
| 0:43 | Use case 4: fix and rescan (11 min) | Claude asks before changing files and before committing: say no to the commit. Show `git diff`, then `git checkout -- sample-app`. |
| 0:54 | Wrap-up and Q&A (6 min) | Point out the five take-home Wiz skills (`wiz-remediate`, `wiz-code-to-cloud`, `wiz-threat-impact`, `wiz-verify-fix`, `wizos-migrate`) they can drop into real repos, service accounts for automation (README appendix), and MCP activity in Settings > Audit Log (`Wiz-MCP-Server/remote`). |

## Known scan results (dev tenant, wizcli v1.88.0, macOS)

`wizcli scan dir sample-app --no-publish --by-policy-hits DISABLED`, exit 0,
verdict WARN_BY_POLICY:

- **Libraries (8):** lodash 4.17.20 in each service: CVE-2021-23337 (HIGH,
  public exploit), CVE-2026-4800 (HIGH, public exploit, fixed in 4.18.0),
  CVE-2020-28500 (MEDIUM), CVE-2025-13465 (MEDIUM). Upgrading to 4.18.1
  passes the API tests and `npm audit` is clean.
- **IaC (37):** 1 CRITICAL (S3 bucket public write), 12 HIGH (security group
  open on 22 and 80, S3 Block Public Access off, public read policy,
  Dockerfile with no `USER`), plus MEDIUM, LOW and INFO.
- **SAST: none.** The command injection in `services/api/src/server.js` was
  not reported, even when scanning a standalone git checkout. Most likely the
  dev tenant lacks Wiz Code SAST; not confirmed.
- **Secrets: none.** The fake `PAYMENTS_API_KEY` is not flagged by wizcli.

## Untested pieces

- `wizcli-scan.ps1` and `check-mcp-auth.ps1` have **never been run**. On
  Windows, Claude Code runs commands through Git Bash, and `CLAUDE.md` tells
  Claude to prefer the `.sh` scripts. The `.sh` scan script was run on macOS
  only, not on Windows Git Bash.
- The wizcli PowerShell install snippet in README.md hasn't been run on
  Windows yet (the download URL `wizcli-windows-amd64.exe` is now confirmed
  against Wiz's official *Set Up Wiz CLI for Local Scans* docs).
- All three Wiz console link patterns in `CLAUDE.md` and `wiz-core` (Issue,
  Issue + Entity drawer, and standalone Explorer Entity) are click-tested on a
  commercial tenant and open directly.

## Fallback plan

| Failure | What to do |
| --- | --- |
| MCP sign-in fails for many attendees (toggle, SSO, proxy) | Drive use cases 1 and 2 from your screen on your account. Attendees continue with wizcli (3 and 4), which doesn't need MCP. |
| MCP fails for everyone, including you | Play the recording of 1 and 2. In use case 4, Claude runs in local-only mode and says so; that's still a useful demo. |
| wizcli blocked (SmartScreen, IT policy) or can't authenticate | Pair attendees with someone whose wizcli works, or run 3 and 4 from your screen. Attendees can still do 1 and 2. |
| npm blocked (proxy) in use case 4 | Claude can't update the lockfile and should mark the fix "needs review". Show the diff anyway and explain; or run it on your machine. |
| Prompt gives a thin or wrong answer | Re-ask more narrowly ("only critical, only open, show IDs"). It's a good moment to talk about why the skill says to keep queries short. |
| Tenant has no critical issues or no exposure | Switch use case 1 to "high" and use case 2 to an inventory question: "How many cloud accounts are connected to Wiz, by provider?" |
