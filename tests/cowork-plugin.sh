#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034  # checks are eval'd strings
# Offline tests for cowork/build_plugin.py (no network, no Cowork/Wiz tenant).
# Usage: tests/cowork-plugin.sh
set -uo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
T="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$T"' EXIT
PASS=0
FAIL=0
PY="$(command -v python3 || command -v python)"

ok() { PASS=$((PASS + 1)); printf '  ok   %s\n' "$1"; }
bad() { FAIL=$((FAIL + 1)); printf '  FAIL %s\n' "$1"; }
check() { if eval "$2"; then ok "$1"; else bad "$1"; sed 's/^/       /' "$T/out.txt"; fi; }
fsha() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

URLS=(--privacy-url https://example.invalid/privacy --terms-url https://example.invalid/terms)
build() { local root="$1"; shift; (cd "$T/work" && "$PY" -I "$root/cowork/build_plugin.py" "$@") >"$T/out.txt" 2>&1; }
zlist() { "$PY" -I -c 'import sys, zipfile; print("\n".join(zipfile.ZipFile(sys.argv[1]).namelist()))' "$1"; }
zcat() { "$PY" -I -c 'import sys, zipfile; sys.stdout.write(zipfile.ZipFile(sys.argv[1]).read(sys.argv[2]).decode())' "$1" "$2"; }
mval() { zcat "$1" manifest.json | "$PY" -I -c 'import json, sys; m = json.load(sys.stdin); print(eval(sys.argv[1], {"m": m}))' "$2"; }

copy_repo() {
  local d="$T/$1"
  mkdir -p "$d/.claude"
  cp -R "$SRC/cowork" "$d/cowork"
  cp -R "$SRC/.claude/skills" "$d/.claude/skills"
  cp "$SRC/CLAUDE.md" "$d/"
  echo "$d"
}

mkdir -p "$T/work"
Z="$T/work/wiz-claude-mcp-cowork.zip"

echo "1. dry run and default build (all 6 skills)"
build "$SRC" "${URLS[@]}" --dry-run; rc=$?
check "dry run exits 0" '[ $rc = 0 ]'
check "dry run writes nothing" '[ -z "$(ls -A "$T/work")" ]'
check "dry run reports checks passed and 6 skills" 'grep -q "checks passed, nothing written. Skills: 6" "$T/out.txt"'

build "$SRC" "${URLS[@]}"; rc=$?
check "build exits 0 and writes zip" '[ $rc = 0 ] && [ -f "$Z" ]'
check "no temp file left behind" '[ "$(ls -A "$T/work")" = "wiz-claude-mcp-cowork.zip" ]'
expected="color.png
manifest.json
outline.png
skills/wiz-code-to-cloud/SKILL.md
skills/wiz-remediate/SKILL.md
skills/wiz-threat-impact/SKILL.md
skills/wiz-triage-issues/SKILL.md
skills/wiz-verify-fix/SKILL.md
skills/wizos-migrate/SKILL.md"
check "zip holds exactly the expected files at root" '[ "$(zlist "$Z")" = "$expected" ]'
check "manifest version is 1.29" '[ "$(mval "$Z" "m[\"manifestVersion\"]")" = "1.29" ]'
check "default package version is 1.0.0" '[ "$(mval "$Z" "m[\"version\"]")" = "1.0.0" ]'
check "default MCP URL uses ?toolset=core" '[ "$(mval "$Z" "m[\"agentConnectors\"][0][\"toolSource\"][\"remoteMcpServer\"][\"mcpServerUrl\"]")" = "https://mcp.app.wiz.io/?toolset=core" ]'
check "default auth is DCR (no authorization object)" '[ "$(mval "$Z" "\"authorization\" in m[\"agentConnectors\"][0][\"toolSource\"][\"remoteMcpServer\"]")" = False ]'
check "websiteUrl defaults to privacyUrl" '[ "$(mval "$Z" "m[\"developer\"][\"websiteUrl\"]")" = "https://example.invalid/privacy" ]'
check "icon sizes are 192x192 and 32x32" '"$PY" -I -c "import struct, sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); s = lambda n: struct.unpack(\">II\", z.read(n)[16:24]); sys.exit(0 if s(\"color.png\") == (192, 192) and s(\"outline.png\") == (32, 32) else 1)" "$Z"'

for sk in wiz-triage-issues wiz-code-to-cloud wiz-threat-impact wiz-remediate wiz-verify-fix wizos-migrate; do
  zcat "$Z" "skills/$sk/SKILL.md" >"$T/$sk.md"
  check "$sk keeps frontmatter first, injects Cowork notes and CLAUDE.md rules" \
    '[ "$(head -2 "$T/$sk.md")" = "$(head -2 "$SRC/.claude/skills/$sk/SKILL.md")" ] && grep -q "^## In Copilot Cowork" "$T/$sk.md" && grep -q "^### Shared Rules (from CLAUDE.md)" "$T/$sk.md" && grep -q "^1\. \*\*Wiz is read-only\.\*\*" "$T/$sk.md"'
done

echo "2. deterministic output and --force"
first="$(fsha "$Z")"
mv "$Z" "$T/first.zip"
build "$SRC" "${URLS[@]}"
check "second build is byte-identical" '[ "$(fsha "$Z")" = "$first" ]'
build "$SRC" "${URLS[@]}"; rc=$?
check "existing output stops without --force" '[ $rc = 1 ] && grep -q "pass --force" "$T/out.txt" && [ "$(fsha "$Z")" = "$first" ]'
build "$SRC" "${URLS[@]}" --force --developer-name "Contoso Security" --version 1.2.0; rc=$?
check "--force overwrites with --developer-name and --version" '[ $rc = 0 ] && [ "$(mval "$Z" "m[\"developer\"][\"name\"]")" = "Contoso Security" ] && [ "$(mval "$Z" "m[\"version\"]")" = "1.2.0" ]'

echo "3. options (--url, --oauth-reference-id, --skills, --id)"
build "$SRC" "${URLS[@]}" --force \
  --url "https://mcp.app.wiz.io/tenant/abc123?toolset=core" \
  --oauth-reference-id "A1bC2dE3" \
  --skills "wiz-triage-issues,wiz-code-to-cloud" \
  --id "11111111-2222-3333-4444-555555555555"; rc=$?
check "member-tenant URL accepted" '[ $rc = 0 ] && [ "$(mval "$Z" "m[\"agentConnectors\"][0][\"toolSource\"][\"remoteMcpServer\"][\"mcpServerUrl\"]")" = "https://mcp.app.wiz.io/tenant/abc123?toolset=core" ]'
check "--oauth-reference-id sets OAuthPluginVault" '[ "$(mval "$Z" "m[\"agentConnectors\"][0][\"toolSource\"][\"remoteMcpServer\"][\"authorization\"]")" = "{'"'"'type'"'"': '"'"'OAuthPluginVault'"'"', '"'"'referenceId'"'"': '"'"'A1bC2dE3'"'"'}" ]'
check "--skills bundles only requested subset" '[ "$(mval "$Z" "len(m[\"agentSkills\"])")" = "2" ] && ! zlist "$Z" | grep -q "wizos-migrate"'
check "--id overrides package GUID" '[ "$(mval "$Z" "m[\"id\"]")" = "11111111-2222-3333-4444-555555555555" ]'

echo "4. refusals write nothing"
rm -f "$Z"
refuse() {
  local name="$1" text="$2"; shift 2
  build "$SRC" "$@"; local rc=$?
  check "$name" '[ $rc = 1 ] && grep -q -- "$text" "$T/out.txt" && [ -z "$(ls -A "$T/work")" ]'
}
refuse "http MCP URL" "must start with https://" "${URLS[@]}" --url "http://mcp.app.wiz.io/?toolset=core"
refuse "URL with credentials" "contains credentials" "${URLS[@]}" --url "https://user:pw@mcp.app.wiz.io/?toolset=core"
refuse "URL with secret query param" "credential-like query" "${URLS[@]}" --url "https://mcp.app.wiz.io/?token=abc"
refuse "http privacy URL" "developer.privacyUrl must start" --privacy-url http://example.invalid/p --terms-url https://example.invalid/t
refuse "invalid --id GUID" "id must be a GUID" "${URLS[@]}" --id not-a-guid
refuse "invalid --version semver" "version must be MAJOR.MINOR.PATCH" "${URLS[@]}" --version v1.0
refuse "unknown skill in --skills" "unknown skill" "${URLS[@]}" --skills wiz-nonexistent
refuse "space in --oauth-reference-id" "oauth-reference-id has characters" "${URLS[@]}" --oauth-reference-id "a b"
refuse "developer name > 32 chars" "developer.name is over 32" "${URLS[@]}" --developer-name "An Organization Name That Is Way Too Long"
"$PY" -I -c 'import sys, zlib, struct
c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
raw = b"".join(b"\x00" + b"\x00\x00\x00\xff" * 64 for _ in range(64))
open(sys.argv[1], "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 6, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b""))' "$T/icon64.png"
refuse "wrong color icon size" "192x192" "${URLS[@]}" --color-icon "$T/icon64.png"

build "$SRC" --terms-url https://example.invalid/t; rc=$?
check "missing --privacy-url exits 2" '[ $rc = 2 ] && [ -z "$(ls -A "$T/work")" ]'

echo "5. broken skill trees and CLAUDE.md"
R="$(copy_repo hidden)"
mkdir -p "$R/.claude/skills/wiz-triage-issues/__pycache__"
touch "$R/.claude/skills/wiz-triage-issues/.DS_Store" "$R/.claude/skills/wiz-triage-issues/__pycache__/x.pyc"
build "$R" "${URLS[@]}"; rc=$?
check "hidden and cache files skipped and listed" '[ $rc = 0 ] && grep -q "skipped  skills/wiz-triage-issues/.DS_Store" "$T/out.txt" && ! zlist "$Z" | grep -Eq "DS_Store|pycache"'
rm -f "$Z"

R="$(copy_repo badname)"
sed -i.bak 's/^name: wiz-triage-issues$/name: Wiz_Triage/' "$R/.claude/skills/wiz-triage-issues/SKILL.md" && rm "$R/.claude/skills/wiz-triage-issues/SKILL.md.bak"
build "$R" "${URLS[@]}"; rc=$?
check "invalid skill name stops (ASKILL-P006, P007)" '[ $rc = 1 ] && grep -q ASKILL-P006 "$T/out.txt" && grep -q ASKILL-P007 "$T/out.txt" && [ -z "$(ls -A "$T/work")" ]'

R="$(copy_repo badfile)"
touch "$R/.claude/skills/wiz-triage-issues/a#b.md" "$R/.claude/skills/wiz-triage-issues/con.md"
build "$R" "${URLS[@]}"; rc=$?
check "disallowed filename chars and reserved Windows names stop" '[ $rc = 1 ] && grep -q "characters Cowork doesn" "$T/out.txt" && grep -q "reserved Windows name" "$T/out.txt"'

R="$(copy_repo norules)"
printf '# Missing rules section\n' >"$R/CLAUDE.md"
build "$R" "${URLS[@]}"; rc=$?
check "CLAUDE.md without rules section stops" '[ $rc = 1 ] && grep -q "no .## Rules for every Wiz task. section" "$T/out.txt" && [ -z "$(ls -A "$T/work")" ]'

echo
echo "$PASS passed, $FAIL failed"
[ "$FAIL" = 0 ]
