# Facilitator Notes

For the person running the workshop. Attendees only need [README.md](README.md).

---

## The day before

### Wiz tenant checklist

- [ ] **Wiz MCP toggle is on** (**Settings > AI Features & Tokens**) for the
      exact tenant attendees will use. For member tenants, the Tenant Manager
      toggle does not cover them and `.mcp.json` needs
      `https://mcp.app.wiz.io/tenant/<TENANT_ID>?toolset=core`.
- [ ] **Attendee Wiz users have a read-only role.** With OAuth, Claude acts
      with the signed-in user's role. Remind the room to approve only
      `read:all` and leave optional permissions (like
      `create:penetration_test_findings`) unticked; `?toolset=core` and a
      read-only role add defense in depth.
- [ ] **Seeded content exists:** confirm the tenant has at least 5 open
      critical issues (ideally at least one with a **Green Agent remediation
      plan** — check `has_code_remediation=true`) and internet-exposed
      resources so Labs 1 and 2 show rich output. Test every prompt on an
      attendee-level account.
- [ ] **`wizcli` auth works for attendees:** either share credentials from a
      **Wiz CLI deployment** (**Settings > Deployments**), or confirm
      `wizcli auth --use-device-code` works *(requires the Wiz Code add-on and
      `create:security_scans`, included in the built-in **Developer** role)*.
- [ ] **Check SAST availability for Lab 4:** on the dev tenant, `wizcli`
      returned **no SAST results** for `sample-app` (see [Known scan results](#known-scan-results-dev-tenant-wizcli-v1880-macos)).
      If the workshop tenant has Wiz Code SAST, confirm the command injection
      appears; otherwise let the room know upfront.

### Laptop & projector checklist

- [ ] Run a fresh clone on Windows: `claude`, `/mcp` → `wiz` → **Authenticate**,
      then complete Labs 1–4 end to end.
- [ ] Test downloading `wizcli.exe` on a managed Windows laptop to check for
      SmartScreen / Defender prompts.
- [ ] Record a short backup video of Labs 1–4 in case of Wi-Fi or SSO issues.
- [ ] **2-minute terminal polish before going live:**
  - Use **Windows Terminal** (not legacy `cmd.exe`) or macOS Terminal/iTerm2 so
    color badges (`🔴`, `🟠`, `✅`, `🤖`) and attack-path arrows (`──▶`) render cleanly.
  - Bump terminal font size (`Cmd +` / `Ctrl +`) and keep the window ~100–120
    columns wide so summary tables don't wrap.
  - Inside Claude Code, run `/theme` to choose a high-contrast theme (`light`
    for bright conference rooms, `dark-ansi` on dark screens) and `/color blue`
    for a Wiz-blue prompt bar.

---

## Run of show (about 60 minutes)

| Time | Block | Key talking points |
| --- | --- | --- |
| `0:00` | **Intro** *(5 min)* | What MCP is (`?toolset=core`), what `wizcli` is, and why everything Wiz-side stays read-only. Show how tiny the repo is: `.mcp.json`, `CLAUDE.md`, 6 single-file skills, and `sample-app/`. |
| `0:05` | **Connect** *(10 min)* | Clone, `claude`, `/mcp` → Authenticate, `wizcli auth`. Remind the room to leave optional consent-screen permissions (`create:penetration_test_findings`) unticked — only `read:all` is needed. Walk the room; most hiccups happen here. |
| `0:15` | **Lab 1 · Triage & Green Agent** *(10 min)* | `wiz-triage-issues`. Highlight the color-coded summary table, clickable Wiz Issue + Explorer links, attack path, and **🤖 Green Agent** fix/rollback plan. Run the follow-up prompt if the top 5 lack Green Agent yet. |
| `0:25` | **Lab 2 · Exposure & Blast Radius** *(8 min)* | `wiz-code-to-cloud`. Have attendees click an Explorer link into Wiz and trace the `Internet ──▶ Workload ──▶ Identity ──▶ Data` chain. |
| `0:33` | **Lab 3 · Rapid CVE Impact** *(7 min)* | `wiz-threat-impact`. Checks both the live Wiz tenant and local `sample-app/` for `CVE-2021-23337` (or a CVE/advisory the room picks). Clean bridge from cloud to local code. |
| `0:40` | **Lab 4 · Local Scan, Fix & Verify** *(13 min)* | `wiz-remediate` + `wiz-verify-fix`. `--no-publish` keeps scans off the portal; two `lodash` findings (one per service) + Terraform IaC criticals; call out SAST gap if missing. Decline commit, show `git diff`, run `git checkout -- sample-app`. |
| `0:53` | **Wrap-up, WizOS & Cowork** *(7 min)* | Optionally demo `wizos-migrate` on `sample-app/services/api/Dockerfile`. Highlight dropping `.mcp.json` + `.claude/skills/` into connected repos, packaging the same 6 skills for **Microsoft 365 Copilot Cowork** (`cowork/build_plugin.py`, [cowork/README.md](cowork/README.md)), opt-in [examples/git-hooks/](examples/git-hooks/README.md), service accounts for automation, and MCP activity in **Settings > Audit Log** (`Wiz-MCP-Server/remote`). |

---

## Known scan results (dev tenant, `wizcli` v1.88.0, macOS)

`wizcli scan dir sample-app --no-publish --by-policy-hits DISABLED` → exit `0`, verdict `WARN_BY_POLICY`:

- **Libraries (8):** `lodash 4.17.20` in both `services/api` and `services/batch`
  — `CVE-2021-23337` (HIGH, public exploit), `CVE-2026-4800` (HIGH, public
  exploit, fixed in `4.18.0`), `CVE-2020-28500` (MEDIUM), `CVE-2025-13465`
  (MEDIUM). Upgrading to `4.18.1` passes API tests and clears `npm audit`.
- **IaC (37):** 1 `🔴 CRITICAL` (S3 bucket public write), 12 `🟠 HIGH`
  (security group open on 22 and 80, S3 Block Public Access off, public read
  policy, Dockerfile missing `USER`), plus MEDIUM, LOW, and INFO.
- **SAST: none.** Command injection in `services/api/src/server.js` was not
  reported, likely because the dev tenant lacks Wiz Code SAST (not confirmed).
- **Secrets: none.** Fake `PAYMENTS_API_KEY` is not flagged by `wizcli`.

---

## Verified vs. untested pieces

- **Verified:**
  - All three Wiz console link formats in [CLAUDE.md](CLAUDE.md) (Issue, Issue + Entity drawer, standalone Explorer Entity) are click-tested on a commercial tenant.
  - Windows `wizcli` download URL (`wizcli-windows-amd64.exe`) matches Wiz's official *Set Up Wiz CLI for Local Scans* docs.
  - `https://mcp.app.wiz.io/?toolset=core` exposes ~40 curated read-only tools directly, including `get_green_agent_analysis` and Wiz playbooks.
  - Copilot Cowork package (`cowork/build_plugin.py`) passes 40 offline checks (`tests/cowork-plugin.sh`), validates with 0 errors against Microsoft's official Teams `v1.29` JSON schema, and Wiz's OAuth metadata confirms Dynamic Client Registration (`https://mcp.app.wiz.io/oauth2/register`, `S256` PKCE).
- **Untested:**
  - Windows PowerShell `wizcli` install snippet, PATH pickup, and SmartScreen/Defender behavior on a managed Windows laptop.
  - Live upload of `wiz-claude-mcp-cowork.zip` into a Microsoft 365 Copilot Cowork tenant.

---

## Fallback plan

| Failure | Recovery |
| --- | --- |
| MCP sign-in fails for many attendees (toggle, SSO, proxy) | Drive Labs 1–3 from your screen; attendees run Lab 4 locally with `wizcli` (no MCP needed). |
| MCP fails for everyone, including facilitator | Play the backup recording for Labs 1–3. Lab 4 still runs live in `wiz-remediate`'s local `wizcli` fallback mode. |
| `wizcli` blocked by SmartScreen/Defender or auth fails | Pair attendees on working laptops or drive Lab 4 on the projector; Labs 1–3 still work via MCP. |
| `npm` blocked by corporate proxy in Lab 4 | Claude flags the lockfile update for review; walk through the diff on screen. |
| Prompt returns a thin or off-format answer | Re-prompt narrowly: *"Only open critical issues, include Green Agent remediation plans, direct Wiz links, and compact cards."* |
| Tenant has no critical issues or exposure | Switch Lab 1 to `HIGH` severity and Lab 2 to an inventory prompt: *"How many cloud accounts are connected to Wiz, by provider?"* |
