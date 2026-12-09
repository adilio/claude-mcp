#!/usr/bin/env bash
# Wiz CLI pre-push hook: scans the full repository before pushing.
# Opt-in example — not active in this workshop repo unless you install it.
# Works on macOS, Linux, and Windows Git Bash.
set -uo pipefail

WIZCLI="${WIZCLI:-wizcli}"
POLICY="${WIZ_HOOK_POLICY:-}"

if ! command -v "$WIZCLI" >/dev/null 2>&1; then
  echo "[wiz] wizcli not found; skipping scan."
  exit 0
fi

cmd=("$WIZCLI" scan dir . --no-publish --ignore-comments)
if [ -n "$POLICY" ]; then
  cmd+=(--policies "$POLICY")
fi

# Optional IaC diff-based mode (once CI baselines exist on the default branch):
# export WIZ_CI_COLLECT_PARAMS=true WIZ_CI_REPO="<repo-name>"
# cmd+=(--diff-scan --baseline-branches=main)

"${cmd[@]}"
rc=$?

case $rc in
  0) exit 0 ;;
  4)
    echo "[wiz] Push blocked by Wiz policy${POLICY:+ '$POLICY'}. Fix the findings above or add a reviewed exception to .wiz."
    exit 1
    ;;
  3)
    echo "[wiz] wizcli auth failed. Run: wizcli auth --use-device-code (allowing push; PR scan still applies)."
    exit 0
    ;;
  *)
    echo "[wiz] wizcli scan error (exit $rc). Allowing push; PR scan still applies."
    exit 0
    ;;
esac
