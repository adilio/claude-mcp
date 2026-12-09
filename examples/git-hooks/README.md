# Reference: Local `wizcli` Git Hooks (Beyond the Workshop)

These scripts are **opt-in reference examples** — they are not active during
the workshop. Copy them into your own repos (or host them in a central internal
`wiz-hooks` repo) once your team is ready for deterministic local guardrails on
both **Windows** (Git Bash) and **macOS/Linux**.

## Layered local-to-PR model

| Stage | Tool | OS | Role |
| --- | --- | --- | --- |
| On save | Wiz IDE Extension | Windows, macOS, Linux | Fast linter feedback while coding (never blocks) |
| AI agent edits | Wiz Dev Companion (Preview) | macOS | Background scan + gates agent-authored commits |
| `git commit` | `wiz-precommit.sh` | Windows (Git Bash), macOS, Linux | Scans **staged Git index blobs** only (fast; stops secrets & criticals entering history) |
| `git push` | `wiz-prepush.sh` | Windows (Git Bash), macOS, Linux | Scans **full directory** (adds repo/lockfile context; optional `--diff-scan` for IaC) |
| Pull Request | Wiz VCS Connector PR scan | Cloud (GitHub / ADO) | **Authoritative gate** — cannot be bypassed with `git commit --no-verify` |

## Design choices in these scripts

- **Fail-closed on policy (`exit 4`), fail-open on tool/auth errors (`exit 1`/`3`):** a VPN drop or expired token won't stop work; PR scanning still enforces downstream.
- **Device-code auth, no shared secrets:** developers run `wizcli auth --use-device-code` (requires the Wiz Code add-on and `create:security_scans`, included in the built-in **Developer** role).
- **`--no-publish` and `--ignore-comments`:** keeps local experiments off Code & Build Scans and honors inline IaC ignore comments plus a repo-root `.wiz` exception file.
- **Dedicated local policy:** set `WIZ_HOOK_POLICY="Local Hook - Block"` to point hooks at a narrow Block CI/CD policy (for example Secrets + Critical IaC + Critical/High fixable CVEs) so commit hooks stay fast and low-noise.

## Try it in a repo

```bash
pip install pre-commit
cp examples/git-hooks/.pre-commit-config.yaml .pre-commit-config.yaml
pre-commit install
```
