# Local `wizcli` Git Hooks (Opt-In Reference)

> 💡 **Reference only — not active during the workshop.** Copy these scripts
> into your own repositories (or a shared internal `wiz-hooks` repo) when your
> team is ready for deterministic local guardrails across **Windows** (Git
> Bash) and **macOS/Linux**.

## Layered local-to-PR defense model

| Stage | Tool | OS | Role |
| --- | --- | --- | --- |
| On save | Wiz IDE Extension | Windows, macOS, Linux | Fast linter feedback while coding *(never blocks)* |
| AI agent edits | Wiz Dev Companion *(Preview)* | macOS | Background scan + gates agent-authored commits |
| `git commit` | [`wiz-precommit.sh`](wiz-precommit.sh) | Windows (Git Bash), macOS, Linux | Scans **staged Git index blobs** only *(fast; blocks secrets & criticals before history)* |
| `git push` | [`wiz-prepush.sh`](wiz-prepush.sh) | Windows (Git Bash), macOS, Linux | Scans **full directory** *(adds lockfile context; optional `--diff-scan` for IaC)* |
| Pull Request | Wiz VCS Connector PR scan | Cloud (GitHub / ADO) | **Authoritative gate** — cannot be bypassed with `--no-verify` |

## Key design choices

- **Fail-closed on policy (`exit 4`), fail-open on tool/auth errors (`exit 1`/`3`):** a VPN drop or expired token won't stall developers; PR scanning still enforces downstream.
- **Per-user device-code auth (no shared keys):** developers run `wizcli auth --use-device-code` *(requires the Wiz Code add-on and `create:security_scans`, included in Wiz's built-in **Developer** role)*.
- **`--no-publish` and `--ignore-comments`:** keeps local experiments off Wiz Code & Build Scans while respecting inline IaC ignore comments and repo-root `.wiz` exceptions.
- **Fast local policy:** set `WIZ_HOOK_POLICY="Local Hook - Block"` to target a narrow CI/CD Block policy (e.g., Secrets + Critical IaC + Critical/High fixable CVEs) for low-noise commits.

## Quick start in your own repo

```bash
pip install pre-commit
cp examples/git-hooks/.pre-commit-config.yaml .pre-commit-config.yaml
pre-commit install
```
