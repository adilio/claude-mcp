# `sample-app` (Synthetic Workshop Target)

> ⚠️ **Synthetic app — never deploy.** Security issues below are planted on
> purpose so `wizcli` and Claude Code have realistic findings to scan, explain,
> fix, and verify. `PAYMENTS_API_KEY` is fake and inert.

## Planted findings

| Severity | Category | Path | Finding |
| --- | --- | --- | --- |
| 🔴 CRITICAL | IaC | `infra/main.tf` | S3 bucket open to public write (plus Block Public Access disabled) |
| 🟠 HIGH | CVE | `services/api/package.json` | `lodash 4.17.20` (`CVE-2021-23337`, `CVE-2026-4800`, and others) |
| 🟠 HIGH | CVE | `services/batch/package.json` | `lodash 4.17.20` again *(counted as a separate finding)* |
| 🟠 HIGH | IaC | `infra/main.tf` | Security group open to `0.0.0.0/0` on ports `22` and `80` |
| 🟠 HIGH | SAST | `services/api/src/server.js` | `/ping` passes `host` query param to `child_process.exec` *(reported only when Wiz Code SAST is enabled)* |
| 🟡 MEDIUM | Secret | `services/api/src/config.js` | Hard-coded fake `PAYMENTS_API_KEY` |
| 🟡 MEDIUM | Container | `services/api/Dockerfile` | Runs as `root` (no `USER`) + Node base image *(good candidate for `wizos-migrate`)* |

## Common commands

**Run unit tests** *(requires Node.js 20+)*:

```bash
cd sample-app/services/api && npm ci && npm test
```

**Scan locally without publishing to Wiz:**

```bash
wizcli scan dir sample-app --no-publish --by-policy-hits DISABLED
```

**Reset `sample-app/` after workshop edits** *(from the repo root)*:

```bash
git checkout -- sample-app
```
