# Third-Party Notices

The following skills in `.claude/skills/` are adapted for Claude Code from
[wiz-sec-public/wiz-codex-plugin](https://github.com/wiz-sec-public/wiz-codex-plugin)
(Copyright 2026 Wiz, Inc.), licensed under the Apache License, Version 2.0:

- `.claude/skills/wiz-remediate/SKILL.md`
- `.claude/skills/wiz-code-to-cloud/SKILL.md`
- `.claude/skills/wiz-threat-impact/SKILL.md`
- `.claude/skills/wiz-verify-fix/SKILL.md`
- `.claude/skills/wizos-migrate/SKILL.md`

Modifications made for this workshop repository:
- Removed Codex-specific metadata (`agents/openai.yaml`) and references to Codex Security handoff.
- Added Claude Code workshop rules (`CLAUDE.md`): click-tested Wiz console deep links, a local `wizcli` fallback in `wiz-remediate` for unconnected repos, Windows Git Bash compatibility (`${TMPDIR:-/tmp}`), `--no-publish` defaults, and explicit confirmation before editing or committing.

You may obtain a copy of the Apache License, Version 2.0 at:
https://www.apache.org/licenses/LICENSE-2.0
