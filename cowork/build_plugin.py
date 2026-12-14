#!/usr/bin/env python3
"""Build a Microsoft 365 Copilot Cowork plugin package (.zip) from this repo.

Copilot Cowork doesn't read a repo's CLAUDE.md, .claude/skills/, or .mcp.json.
It loads plugins: a Microsoft 365 app package (.zip) with a manifest.json
(Unified App Manifest v1.29), two icons, skills/<name>/SKILL.md folders, and
MCP servers declared as agentConnectors.

This script packages the repo's Wiz skills and Remote Wiz MCP Server connector
(?toolset=core, read-only), injects Cowork runtime notes and the shared rules
from CLAUDE.md into each SKILL.md, validates the package against Microsoft's
v1.29 manifest and ASKILL-* rules, and writes the .zip only if every check
passes.

Usage:
  python3 cowork/build_plugin.py --privacy-url URL --terms-url URL [options]

Options:
  --out FILE                Package to write (default wiz-claude-mcp-cowork.zip
                            in the current directory)
  --force                   Overwrite --out if it exists
  --dry-run                 Print the manifest and file list; write nothing
  --privacy-url URL         Your organization's privacy statement (required)
  --terms-url URL           Your organization's terms of use (required)
  --website-url URL         Developer website (default: --privacy-url)
  --developer-name NAME     Developer name shown in Cowork, max 32 chars
                            (default: the template's)
  --url URL                 Wiz MCP endpoint (default:
                            https://mcp.app.wiz.io/?toolset=core).
                            Member tenants:
                            https://mcp.app.wiz.io/tenant/<ID>?toolset=core
  --oauth-reference-id ID   Use a pre-registered OAuth client
                            (authorization type OAuthPluginVault). Without it
                            the connector omits authorization and Cowork uses
                            Dynamic Client Registration (DCR)
  --skills LIST             Comma-separated subset of skills to bundle
                            (default: all 6 skills in manifest.json)
  --version MAJOR.MINOR.PATCH
                            Package version override (default: template's)
  --id GUID                 Package id override (default: template's)
  --color-icon FILE         192x192 PNG (default: generated)
  --outline-icon FILE       32x32 PNG, white on transparent (default: generated)

Exit codes: 0 built (or dry run passed), 1 a check failed and nothing was
written, 2 usage error. Needs Python 3.8+ standard library only.
"""

import argparse
import json
import os
import re
import struct
import sys
import tempfile
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_SKILLS = [
    "wiz-triage-issues",
    "wiz-code-to-cloud",
    "wiz-threat-impact",
    "wiz-remediate",
    "wiz-verify-fix",
    "wizos-migrate",
]
ZIP_DATE = (1980, 1, 1, 0, 0, 0)

# Microsoft Teams Unified App Manifest v1.29 & Cowork plugin rules.
MAX_SKILLS = 20
MAX_CONNECTORS = 10
MAX_FOLDER_LEN = 256
MAX_COMPANIONS = 20
MAX_COMPANION_BYTES = 5 * 1024 * 1024
MAX_COMPANION_TOTAL = 10 * 1024 * 1024
MAX_SKILL_NAME = 64
MAX_SKILL_DESC = 1024
MAX_CONN_ID = 64
MAX_CONN_NAME = 128
MAX_CONN_DESC = 4000
MAX_REF_ID = 128

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEGMENT = re.compile(r"^[A-Za-z0-9 _.!-]+$")
RESERVED = (
    {"CON", "PRN", "AUX", "NUL"}
    | {"COM%d" % i for i in range(1, 10)}
    | {"LPT%d" % i for i in range(1, 10)}
)
GUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
LIMITS = {
    ("name", "short"): 30,
    ("name", "full"): 100,
    ("description", "short"): 80,
    ("description", "full"): 4000,
    ("developer", "name"): 32,
}

URL_SECRET = re.compile(
    r"(?i)[?&](token|key|secret|password|passwd|auth|sig|signature|code|access_token|client_secret)="
)


class Refuse(Exception):
    pass


def check_url(url, what):
    if not isinstance(url, str) or not url:
        return "%s is missing" % what
    if re.search(r'[\s"\\|<>`]', url):
        return "%s has characters that aren't allowed" % what
    if not re.match(r"^https://[^\s/?#]+", url):
        return "%s must start with https://" % what
    if re.match(r"^https://[^/]*@", url):
        return "%s contains credentials" % what
    if URL_SECRET.search(url):
        return "%s carries a credential-like query parameter" % what
    if len(url) > 2048:
        return "%s is longer than 2048 characters" % what
    return None


# ---------- inputs from the repo ----------


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def shared_rules():
    """Extract the '## Rules for every Wiz task' numbered list from CLAUDE.md."""
    text = read(os.path.join(ROOT, "CLAUDE.md"))
    m = re.search(r"^## Rules for every Wiz task\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise Refuse("CLAUDE.md has no '## Rules for every Wiz task' section")
    body = m.group(1).strip()
    if not re.match(r"^1\. ", body):
        raise Refuse("CLAUDE.md rules section doesn't start with '1. '")
    return "### Shared Rules (from CLAUDE.md)\n\n" + body + "\n"


def frontmatter(text, where):
    if not text.startswith("---\n"):
        raise Refuse("%s: no YAML frontmatter (ASKILL-P003)" % where)
    end = text.find("\n---\n", 4)
    if end < 0:
        raise Refuse("%s: frontmatter isn't closed with --- (ASKILL-P003)" % where)
    fields = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            continue
        v = m.group(2).strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        fields[m.group(1)] = v
    return fields, end + len("\n---\n")


def packaged_skill_md(name, rules_block):
    """SKILL.md with Cowork notes and shared CLAUDE.md rules inserted after the title."""
    src = read(os.path.join(ROOT, ".claude", "skills", name, "SKILL.md"))
    _, body_at = frontmatter(src, "%s/SKILL.md" % name)
    head, body = src[:body_at], src[body_at:]
    notes = read(os.path.join(HERE, "skill-notes.md")).rstrip("\n")
    insert = notes + "\n\n" + rules_block.rstrip("\n") + "\n\n"

    # Insert right after the first '# Title' (and optional italic attribution line)
    # so it works uniformly whether or not a skill has '##' subsections.
    m = re.match(r"(\s*# [^\n]+\n(?:\s*\n)?(?:\*\([^\n]+\)\*\n(?:\s*\n)?)?)", body)
    if m:
        prefix = m.group(1).rstrip("\n") + "\n\n"
        rest = body[m.end():].lstrip("\n")
        return head + prefix + insert + rest
    return head + "\n" + insert + body.lstrip("\n")


def skill_files(name, rules_block):
    """Return ([(path in zip, bytes), ...], skipped) for one skill."""
    base = os.path.join(ROOT, ".claude", "skills", name)
    if not os.path.isdir(base):
        raise Refuse("skill folder .claude/skills/%s not found" % name)
    files, skipped = [], []
    for d, dirs, names in os.walk(base):
        dirs.sort()
        for dn in list(dirs):
            if dn.startswith(".") or dn == "__pycache__":
                skipped.append(os.path.relpath(os.path.join(d, dn), base) + "/")
                dirs.remove(dn)
        for fn in sorted(names):
            rel = os.path.relpath(os.path.join(d, fn), base).replace(os.sep, "/")
            if fn.startswith(".") or fn.endswith(".pyc"):
                skipped.append(rel)
                continue
            if rel == "SKILL.md":
                data = packaged_skill_md(name, rules_block).encode("utf-8")
            else:
                with open(os.path.join(d, fn), "rb") as f:
                    data = f.read()
            files.append(("skills/%s/%s" % (name, rel), data))
    return files, skipped


# ---------- icons ----------


def png(width, height, pixels):
    """pixels: list of rows of (r, g, b, a). Returns PNG bytes."""
    raw = b"".join(
        b"\x00" + b"".join(struct.pack("BBBB", *p) for p in row) for row in pixels
    )

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def w_icon(size, stroke, background):
    """A crisp 'W' mark, 4x supersampled. background None means transparent."""
    pts = [(0.17, 0.28), (0.335, 0.72), (0.5, 0.40), (0.665, 0.72), (0.83, 0.28)]
    half = stroke / 2.0

    def inside(x, y):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = max(
                0.0,
                min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)),
            )
            px, py = ax + t * dx - x, ay + t * dy - y
            if px * px + py * py <= half * half:
                return True
        return False

    rows = []
    for j in range(size):
        row = []
        for i in range(size):
            hits = sum(
                inside((i + (a + 0.5) / 4) / size, (j + (b + 0.5) / 4) / size)
                for a in range(4)
                for b in range(4)
            )
            cov = hits / 16.0
            if background is None:
                row.append((255, 255, 255, int(round(255 * cov))))
            else:
                r, g, b_ = background
                row.append(
                    (
                        int(round(r + (255 - r) * cov)),
                        int(round(g + (255 - g) * cov)),
                        int(round(b_ + (255 - b_) * cov)),
                        255,
                    )
                )
        rows.append(row)
    return png(size, size, rows)


def png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def icon(path, size, stroke, background, what):
    if path:
        with open(path, "rb") as f:
            data = f.read()
    else:
        data = w_icon(size, stroke, background)
    dims = png_size(data)
    if dims != (size, size):
        raise Refuse("%s must be a %dx%d PNG" % (what, size, size))
    return data


# ---------- checks ----------


def check_skill(entry, files, problems):
    folder = entry.get("folder") if isinstance(entry, dict) else None
    if not folder:
        problems.append("an agentSkills entry has no folder (ASKILL-M001)")
        return
    if len(folder) > MAX_FOLDER_LEN:
        problems.append(
            "%s: folder path over %d characters (ASKILL-M003)"
            % (folder, MAX_FOLDER_LEN)
        )
    prefix = folder[2:] if folder.startswith("./") else folder
    prefix = prefix.rstrip("/") + "/"
    mine = {p[len(prefix) :]: d for p, d in files.items() if p.startswith(prefix)}
    if not mine:
        problems.append("%s: folder not in the package (ASKILL-P001)" % folder)
        return
    if "SKILL.md" not in mine:
        problems.append("%s: no SKILL.md (ASKILL-P002)" % folder)
        return
    try:
        fields, _ = frontmatter(mine["SKILL.md"].decode("utf-8"), folder + "/SKILL.md")
    except Refuse as e:
        problems.append(str(e))
        return
    name, desc = fields.get("name", ""), fields.get("description", "")
    last = prefix.rstrip("/").rsplit("/", 1)[-1]
    if not name:
        problems.append("%s: frontmatter has no name (ASKILL-P004)" % folder)
    elif name != last:
        problems.append(
            "%s: name %r doesn't match the folder name (ASKILL-P006)" % (folder, name)
        )
    if name and (not KEBAB.match(name) or len(name) > MAX_SKILL_NAME):
        problems.append(
            "%s: name must be kebab-case, 1-%d characters (ASKILL-P007)"
            % (folder, MAX_SKILL_NAME)
        )
    if not desc:
        problems.append("%s: frontmatter has no description (ASKILL-P005)" % folder)
    elif len(desc) > MAX_SKILL_DESC:
        problems.append(
            "%s: description over %d characters" % (folder, MAX_SKILL_DESC)
        )
    companions = {p: d for p, d in mine.items() if p != "SKILL.md"}
    if len(companions) > MAX_COMPANIONS:
        problems.append(
            "%s: %d companion files, limit %d"
            % (folder, len(companions), MAX_COMPANIONS)
        )
    if sum(len(d) for d in companions.values()) > MAX_COMPANION_TOTAL:
        problems.append("%s: companion files over 10 MB in total" % folder)
    for p, d in sorted(companions.items()):
        if len(d) > MAX_COMPANION_BYTES:
            problems.append("%s/%s: over 5 MB" % (folder, p))
        if "\\" in p or "\x00" in p or p.startswith("/"):
            problems.append("%s/%s: not a plain relative path" % (folder, p))
            continue
        for seg in p.split("/"):
            if seg in ("", ".", "..") or seg.startswith("."):
                problems.append(
                    "%s/%s: hidden or relative segment %r" % (folder, p, seg)
                )
            elif not SEGMENT.match(seg):
                problems.append(
                    "%s/%s: %r has characters Cowork doesn't allow" % (folder, p, seg)
                )
            elif seg.split(".", 1)[0].upper() in RESERVED:
                problems.append(
                    "%s/%s: %r is a reserved Windows name" % (folder, p, seg)
                )


def check_manifest(m, files, problems):
    if m.get("manifestVersion") != "1.29":
        problems.append("manifestVersion must be '1.29'")
    if not isinstance(m.get("id"), str) or not GUID.match(m["id"]):
        problems.append("id must be a GUID")
    if not isinstance(m.get("version"), str) or not SEMVER.match(m["version"]):
        problems.append("version must be MAJOR.MINOR.PATCH")
    if not isinstance(m.get("accentColor"), str) or not HEX.match(m["accentColor"]):
        problems.append("accentColor must be #RRGGBB")
    for (a, b), limit in LIMITS.items():
        v = (m.get(a) or {}).get(b)
        if not isinstance(v, str) or not v.strip():
            problems.append("%s.%s is missing" % (a, b))
        elif len(v) > limit:
            problems.append("%s.%s is over %d characters" % (a, b, limit))
    dev = m.get("developer") or {}
    for k in ("websiteUrl", "privacyUrl", "termsOfUseUrl"):
        p = check_url(dev.get(k), "developer." + k)
        if p:
            problems.append(p)
    for k in ("color", "outline"):
        f = (m.get("icons") or {}).get(k)
        if not f or f not in files:
            problems.append("icons.%s file not in the package" % k)

    skills = m.get("agentSkills") or []
    if len(skills) > MAX_SKILLS:
        problems.append("more than %d agentSkills (ASKILL-M002)" % MAX_SKILLS)
    folders = [s.get("folder") for s in skills if isinstance(s, dict)]
    if len(folders) != len(set(folders)):
        problems.append("duplicate agentSkills folders (ASKILL-P008)")
    for s in skills:
        check_skill(s, files, problems)

    conns = m.get("agentConnectors") or []
    if len(conns) > MAX_CONNECTORS:
        problems.append("more than %d agentConnectors" % MAX_CONNECTORS)
    ids = [c.get("id") for c in conns if isinstance(c, dict)]
    if len(ids) != len(set(ids)):
        problems.append("agentConnectors ids aren't unique")
    for c in conns:
        if not isinstance(c, dict) or not c.get("id") or not c.get("displayName"):
            problems.append("a connector needs id and displayName")
            continue
        if len(c["id"]) > MAX_CONN_ID:
            problems.append("connector %s: id over %d characters" % (c["id"], MAX_CONN_ID))
        if len(c["displayName"]) > MAX_CONN_NAME:
            problems.append(
                "connector %s: displayName over %d characters" % (c["id"], MAX_CONN_NAME)
            )
        if c.get("description") and len(c["description"]) > MAX_CONN_DESC:
            problems.append(
                "connector %s: description over %d characters" % (c["id"], MAX_CONN_DESC)
            )
        src = c.get("toolSource") or {}
        if list(src.keys()) != ["remoteMcpServer"]:
            problems.append(
                "connector %s: toolSource must declare remoteMcpServer" % c["id"]
            )
            continue
        rs = src["remoteMcpServer"]
        p = check_url(rs.get("mcpServerUrl"), "connector %s mcpServerUrl" % c["id"])
        if p:
            problems.append(p)
        desc_file = (rs.get("mcpToolDescription") or {}).get("file")
        if desc_file and desc_file.lstrip("./") not in files:
            problems.append(
                "connector %s: mcpToolDescription file not in the package" % c["id"]
            )
        auth = rs.get("authorization")
        if auth is not None:
            t = auth.get("type")
            if t not in ("None", "OAuthPluginVault", "ApiKeyPluginVault", "DynamicClientRegistration"):
                problems.append(
                    "connector %s: unknown authorization type %r" % (c["id"], t)
                )
            elif t == "None" and "referenceId" in auth:
                problems.append(
                    "connector %s: referenceId must be absent for type None" % c["id"]
                )
            elif t != "None" and not auth.get("referenceId"):
                problems.append("connector %s: %s needs a referenceId" % (c["id"], t))
            elif auth.get("referenceId") and len(auth["referenceId"]) > MAX_REF_ID:
                problems.append(
                    "connector %s: referenceId over %d characters" % (c["id"], MAX_REF_ID)
                )
            if t == "ApiKeyPluginVault":
                problems.append(
                    "connector %s: API key auth isn't available in Cowork yet" % c["id"]
                )


# ---------- build ----------


def parse_skills(raw):
    if not raw:
        return list(DEFAULT_SKILLS)
    chosen = [s.strip() for s in raw.split(",") if s.strip()]
    if not chosen:
        raise Refuse("--skills must list at least one skill")
    seen = set()
    deduped = []
    for name in chosen:
        if name not in DEFAULT_SKILLS:
            raise Refuse(
                "unknown skill %r (available: %s)" % (name, ", ".join(DEFAULT_SKILLS))
            )
        if name not in seen:
            seen.add(name)
            deduped.append(name)
    return deduped


def build(args):
    m = json.loads(read(os.path.join(HERE, "manifest.json")))
    if args.version:
        m["version"] = args.version
    if args.id:
        m["id"] = args.id
    dev = m["developer"]
    if args.developer_name:
        dev["name"] = args.developer_name
    dev["privacyUrl"] = args.privacy_url
    dev["termsOfUseUrl"] = args.terms_url
    dev["websiteUrl"] = args.website_url or args.privacy_url

    skills = parse_skills(args.skills)
    m["agentSkills"] = [{"folder": "./skills/%s" % s} for s in skills]

    wiz = next(c for c in m["agentConnectors"] if c.get("id") == "wiz")
    rs = wiz["toolSource"]["remoteMcpServer"]
    if args.url:
        rs["mcpServerUrl"] = args.url
    if args.oauth_reference_id:
        if re.search(r"[\s\"'\\]", args.oauth_reference_id):
            raise Refuse("--oauth-reference-id has characters that aren't allowed")
        rs["authorization"] = {
            "type": "OAuthPluginVault",
            "referenceId": args.oauth_reference_id,
        }

    rules_block = shared_rules()
    files = {}
    skipped = []
    for name in skills:
        fs, sk = skill_files(name, rules_block)
        files.update(fs)
        skipped += ["skills/%s/%s" % (name, s) for s in sk]
    files["color.png"] = icon(
        args.color_icon, 192, 0.10, (0x02, 0x54, 0xEC), "--color-icon"
    )
    files["outline.png"] = icon(
        args.outline_icon, 32, 0.13, None, "--outline-icon"
    )
    manifest_bytes = (json.dumps(m, indent=2) + "\n").encode("utf-8")
    files["manifest.json"] = manifest_bytes

    problems = []
    check_manifest(m, files, problems)
    return m, files, skipped, problems


def write_zip(out, files):
    d = os.path.dirname(os.path.abspath(out))
    fd, tmp = tempfile.mkstemp(prefix=".cowork-", suffix=".zip", dir=d)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(files):
                info = zipfile.ZipInfo(p, ZIP_DATE)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if p.endswith((".sh", ".py")) else 0o644) << 16
                z.writestr(info, files[p])
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def main(argv):
    ap = argparse.ArgumentParser(
        prog="build_plugin.py",
        description="Build the Microsoft 365 Copilot Cowork plugin package (.zip).",
    )
    ap.add_argument("--out", default="wiz-claude-mcp-cowork.zip")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--privacy-url", required=True)
    ap.add_argument("--terms-url", required=True)
    ap.add_argument("--website-url")
    ap.add_argument("--developer-name")
    ap.add_argument("--url")
    ap.add_argument("--oauth-reference-id")
    ap.add_argument("--skills")
    ap.add_argument("--version")
    ap.add_argument("--id")
    ap.add_argument("--color-icon")
    ap.add_argument("--outline-icon")
    args = ap.parse_args(argv)  # exits 2 on a usage error

    try:
        m, files, skipped, problems = build(args)
    except (Refuse, OSError, ValueError) as e:
        print("build_plugin: stopped, nothing written: %s" % e, file=sys.stderr)
        return 1
    if problems:
        print(
            "build_plugin: stopped, nothing written. The package would fail these checks:",
            file=sys.stderr,
        )
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1

    for s in skipped:
        print("skipped  %s (hidden or cache file; Cowork doesn't allow it)" % s)
    auth = (
        m["agentConnectors"][0]["toolSource"]["remoteMcpServer"].get("authorization")
        or {}
    ).get("type", "DCR (no authorization object)")
    if args.dry_run:
        print(files["manifest.json"].decode("utf-8"), end="")
        for p in sorted(files):
            print("file     %s (%d bytes)" % (p, len(files[p])))
        print(
            "Dry run: checks passed, nothing written. Skills: %d. Connector auth: %s"
            % (len(m["agentSkills"]), auth)
        )
        return 0
    if os.path.exists(args.out) and not args.force:
        print(
            "build_plugin: stopped, nothing written: %s exists (pass --force to overwrite)"
            % args.out,
            file=sys.stderr,
        )
        return 1
    try:
        write_zip(args.out, files)
    except OSError as e:
        print("build_plugin: stopped: couldn't write %s: %s" % (args.out, e), file=sys.stderr)
        return 1
    print(
        "Wrote %s (%d files, %d skills, version %s). Connector auth: %s"
        % (args.out, len(files), len(m["agentSkills"]), m["version"], auth)
    )
    print(
        "Next: upload it in Cowork (Plugins > Add > Upload) or the Microsoft 365 admin center. See cowork/README.md."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
