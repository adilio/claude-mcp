#!/usr/bin/env bash
# Wiz CLI pre-commit hook: scans staged Git index content only (not unstaged edits).
# Opt-in example — not active in this workshop repo unless you install it.
# Works on macOS, Linux, and Windows Git Bash.
set -uo pipefail

WIZCLI="${WIZCLI:-wizcli}"
POLICY="${WIZ_HOOK_POLICY:-}"

if ! command -v "$WIZCLI" >/dev/null 2>&1; then
  echo "[wiz] wizcli not found; skipping scan. Install: https://docs.wiz.io/docs/set-up-wiz-cli-local"
  exit 0
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Export staged blobs from the Git index into TMP, preserving directory structure.
# --diff-filter=ACMR skips deleted files; -z safely handles spaces in filenames.
count=0
while IFS= read -r -d '' f; do
  mkdir -p "$TMP/$(dirname "$f")"
  git show ":$f" > "$TMP/$f"
  count=$((count + 1))
done < <(git diff --cached --name-only --diff-filter=ACMR -z)

[ "$count" -eq 0 ] && exit 0

# Carry repo-level Wiz exceptions (.wiz) into the scan root if present.
[ -f .wiz ] && cp .wiz "$TMP/.wiz"

repo_name="$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")"
cmd=("$WIZCLI" scan dir "$TMP" --no-publish --ignore-comments --name "pre-commit $repo_name")
if [ -n "$POLICY" ]; then
  cmd+=(--policies "$POLICY")
fi

"${cmd[@]}"
rc=$?

case $rc in
  0) exit 0 ;;
  4)
    echo "[wiz] Commit blocked by Wiz policy${POLICY:+ '$POLICY'}. Fix the findings above or add a reviewed exception to .wiz."
    exit 1
    ;;
  3)
    echo "[wiz] wizcli auth failed. Run: wizcli auth --use-device-code (allowing commit; PR scan still applies)."
    exit 0
    ;;
  *)
    echo "[wiz] wizcli scan error (exit $rc). Allowing commit; PR scan still applies."
    exit 0
    ;;
esac
