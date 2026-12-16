#!/usr/bin/env python3
"""kanjoos: token-saving helpers for AI agents.

Subcommands
  peek FILE...        size, lines and approximate tokens, with advice on how to read it
  outline FILE        headings / functions / JSON keys / distinct log errors, with line numbers
  audit               what your agent loads on every turn (instruction files, skills, MCP servers)
  providers           which free model providers are reachable
  ask TASK            send bulk work to a free model; only the short answer comes back

Standard library only. Python 3.8+.
"""

import argparse
import glob
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request

VERSION = "1.0.1"
USER_AGENT = "kanjoos/" + VERSION + " (+https://github.com/creativeusthad/kanjoos)"

# --------------------------------------------------------------------------- tokens


def approx_tokens(text):
    """Rough token estimate: ~4 ASCII chars per token, ~1 token per non-ASCII char.

    Good enough for "should I read this?" decisions. It is not a billing figure.
    """
    if not text:
        return 0
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    return int(math.ceil((len(text) - non_ascii) / 4.0)) + non_ascii


def fmt_int(n):
    return "{:,}".format(int(n))


def read_text(path, limit=None):
    with open(path, "rb") as fh:
        data = fh.read() if limit is None else fh.read(limit)
    return data.decode("utf-8", errors="replace")


def is_binary(path):
    try:
        with open(path, "rb") as fh:
            return b"\x00" in fh.read(8192)
    except OSError:
        return False


# --------------------------------------------------------------------------- peek

READ_WHOLE_MAX = 8000  # tokens
RANGE_MAX = 25000  # tokens


def advise(tokens):
    if tokens <= READ_WHOLE_MAX:
        return "fine to read whole"
    if tokens <= RANGE_MAX:
        return "search first or read only the ranges you need (try: outline)"
    return "too big to read: search, use outline, or offload with ask"


def peek_path(path):
    if os.path.isdir(path):
        files = []
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".venv", "dist", "build")]
            for name in names:
                full = os.path.join(root, name)
                try:
                    files.append((os.path.getsize(full), full))
                except OSError:
                    pass
        total = sum(size for size, _ in files)
        lines = ["{}  dir  {} files  {} bytes  ~{} tokens if all read".format(
            path, fmt_int(len(files)), fmt_int(total), fmt_int(total / 4))]
        for size, full in sorted(files, reverse=True)[:10]:
            lines.append("    {:>10}  {}".format(fmt_int(size), os.path.relpath(full, path)))
        return "\n".join(lines)
    if not os.path.exists(path):
        return "{}  missing".format(path)
    size = os.path.getsize(path)
    if is_binary(path):
        return "{}  binary  {} bytes  (don't read it as text)".format(path, fmt_int(size))
    text = read_text(path)
    tokens = approx_tokens(text)
    return "{}  {} lines  {} bytes  ~{} tokens  -> {}".format(
        path, fmt_int(text.count("\n") + (1 if text and not text.endswith("\n") else 0)),
        fmt_int(size), fmt_int(tokens), advise(tokens))


# --------------------------------------------------------------------------- outline

MD_EXT = {".md", ".mdx", ".markdown", ".rst"}
PY_EXT = {".py", ".pyi"}
JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
LOG_EXT = {".log", ".out", ".err"}

PY_RE = re.compile(r"^(\s*)(async\s+def|def|class)\s+([A-Za-z_][A-Za-z0-9_]*)")
JS_RE = re.compile(
    r"^\s*(export\s+(default\s+)?)?((async\s+)?function\*?\s+[A-Za-z_$][\w$]*|class\s+[A-Za-z_$][\w$]*"
    r"|(const|let|var)\s+[A-Za-z_$][\w$]*\s*=\s*(async\s*)?(\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>"
    r"|(const|let|var)\s+[A-Za-z_$][\w$]*\s*=\s*(async\s+)?function)")
GENERIC_RE = re.compile(
    r"^\s*((pub(\([a-z]+\))?\s+)?(fn|struct|enum|trait|impl|mod)\s+\w+|func\s+(\([^)]*\)\s*)?\w+"
    r"|(public|private|protected|internal)?\s*(static\s+)?(abstract\s+)?(class|interface|record|enum)\s+\w+"
    r"|def\s+\w+|class\s+\w+|function\s+\w+)")
LOG_LEVEL_RE = re.compile(r"\b(FATAL|CRITICAL|ERROR|SEVERE|WARN(?:ING)?|Exception|Traceback|panic:|Caused by)\b")
LOG_BAD_RE = re.compile(r"\b(FATAL|CRITICAL|ERROR|SEVERE|panic:|Traceback|Caused by|Exception)\b")


def _normalize_log_line(line):
    s = line.strip()
    s = re.sub(r"^\S*\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\S*\s*", "", s)
    s = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<id>", s, flags=re.I)
    s = re.sub(r"\b0x[0-9a-f]+\b", "<hex>", s, flags=re.I)
    s = re.sub(r"\b[0-9a-f]{12,}\b", "<hex>", s, flags=re.I)
    s = re.sub(r"\d+(\.\d+)*", "#", s)
    return s[:200]


def looks_like_log(text):
    sample = text[:20000]
    hits = len(LOG_LEVEL_RE.findall(sample))
    stamps = len(re.findall(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", sample))
    return hits >= 3 or stamps >= 10


CHANGE_RE = re.compile(
    r"\b(deploy(?:ed|ment)?|reload(?:ed|ing)?|config(?:uration)? (?:change|update|reload)|restart(?:ed|ing)?|"
    r"migrat(?:e|ed|ion|ing)|upgrad(?:e|ed|ing)|downgrad(?:e|ed)|roll(?:ed)? ?back|release[d]?|"
    r"start(?:ed|ing) up|startup|shut(?:ting)? ?down|feature flag|changed from)\b"
    r"|\S\s->\s\S", re.I)


def outline_log(lines, limit):
    counts = {}
    signatures = {}
    changes = {}
    for no, line in enumerate(lines, 1):
        if CHANGE_RE.search(line) and not LOG_BAD_RE.search(line):
            sig = _normalize_log_line(line)
            if sig not in changes:
                changes[sig] = (no, line.strip()[:240])
        m = LOG_LEVEL_RE.search(line)
        if not m:
            continue
        level = m.group(1).upper().rstrip(":")
        if level.startswith("WARN"):
            level = "WARN"
        counts[level] = counts.get(level, 0) + 1
        if LOG_BAD_RE.search(line):
            sig = _normalize_log_line(line)
            if sig in signatures:
                signatures[sig][1] += 1
            else:
                signatures[sig] = [no, 1, line.strip()[:240]]
    out = ["log: {} lines".format(fmt_int(len(lines)))]
    if lines:
        out.append("first: L1  {}".format(lines[0].strip()[:160]))
        out.append("last:  L{}  {}".format(len(lines), lines[-1].strip()[:160]))
    if counts:
        out.append("levels: " + ", ".join("{} {}".format(k, fmt_int(v)) for k, v in sorted(counts.items(), key=lambda kv: -kv[1])))
    if signatures:
        out.append("distinct problems (first line, count, text):")
        ranked = sorted(signatures.values(), key=lambda v: v[0])
        for first, count, text in ranked[:limit]:
            out.append("  L{:<7} x{:<5} {}".format(first, count, text))
        if len(ranked) > limit:
            out.append("  ... {} more distinct problems".format(len(ranked) - limit))
    else:
        out.append("no error lines found")
    if changes:
        events = sorted(changes.values())
        first_problem = min(v[0] for v in signatures.values()) if signatures else None
        out.append("changes (deploys, config, restarts, migrations):")
        shown = events[:limit]
        if first_problem:
            before = [e for e in events if e[0] < first_problem]
            if before and before[-1] not in shown:
                shown.append(before[-1])
        for no, text in shown:
            mark = ""
            if first_problem and no < first_problem and (no, text) == max((e for e in events if e[0] < first_problem), default=None):
                mark = "   <- last change before the first problem (L{})".format(first_problem)
            out.append("  L{:<7} {}{}".format(no, text, mark))
        if len(events) > len(shown):
            out.append("  ... {} more change lines".format(len(events) - len(shown)))
    return out


def outline_text(path, text, limit=80, force_log=False):
    ext = os.path.splitext(path)[1].lower()
    lines = text.splitlines()
    out = []
    if force_log or ext in LOG_EXT or (ext in {".txt", ""} and looks_like_log(text)):
        return outline_log(lines, limit)
    if ext == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict):
            out.append("json object, {} keys".format(len(data)))
            for key, value in list(data.items())[:limit]:
                out.append("  {}: {} ~{} tokens".format(key, type(value).__name__, fmt_int(approx_tokens(json.dumps(value)))))
            return out
        if isinstance(data, list):
            out.append("json array, {} items, ~{} tokens".format(fmt_int(len(data)), fmt_int(approx_tokens(text))))
            if data:
                out.append("  first item: " + json.dumps(data[0])[:300])
            return out
    if ext == ".csv" or ext == ".tsv":
        out.append("table: {} rows".format(fmt_int(max(len(lines) - 1, 0))))
        if lines:
            out.append("  header: " + lines[0][:300])
        if len(lines) > 1:
            out.append("  row 1:  " + lines[1][:300])
        return out
    in_fence = False
    for no, line in enumerate(lines, 1):
        hit = None
        if ext in MD_EXT:
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if not in_fence and re.match(r"^#{1,6}\s", line):
                hit = line.rstrip()
        elif ext in PY_EXT:
            m = PY_RE.match(line)
            if m:
                hit = line.rstrip().rstrip(":")
        elif ext in JS_EXT:
            if JS_RE.match(line):
                hit = line.rstrip().rstrip("{").rstrip()
        elif ext in {".yaml", ".yml", ".toml", ".ini"}:
            if re.match(r"^(\[[^\]]+\]|[A-Za-z0-9_.\-\"']+\s*[:=])", line):
                hit = line.rstrip()
        else:
            if GENERIC_RE.match(line):
                hit = line.rstrip().rstrip("{").rstrip()
        if hit is not None:
            out.append("L{:<6} {}".format(no, hit[:160]))
    if ext in MD_EXT and len(out) > limit:
        # Too many headings: drop the deepest levels until the outline fits.
        def level(entry):
            m = re.match(r"L\d+\s+(#+)", entry)
            return len(m.group(1)) if m else 1
        deepest = max(level(e) for e in out)
        kept = out
        while len(kept) > limit and deepest > 1:
            deepest -= 1
            kept = [e for e in out if level(e) <= deepest]
        if len(kept) < len(out):
            hidden = len(out) - len(kept)
            out = kept[:limit] + ["({} deeper headings hidden; grep for a word, or use --max)".format(hidden)]
            if len(kept) > limit:
                out.insert(limit, "... {} more".format(len(kept) - limit))
            return out
    if not out:
        out.append("no structure found; first lines:")
        out.extend("L{:<6} {}".format(i + 1, l[:160]) for i, l in enumerate(lines[:5]))
        out.append("({} lines; use grep to find what you need)".format(fmt_int(len(lines))))
    elif len(out) > limit:
        extra = len(out) - limit
        out = out[:limit] + ["... {} more".format(extra)]
    return out


# --------------------------------------------------------------------------- audit

INSTRUCTION_FILES = [
    "CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md", "AGENTS.md", "AGENTS.override.md",
    "GEMINI.md", ".cursorrules", ".windsurfrules", ".github/copilot-instructions.md", ".clinerules",
]
HOME_INSTRUCTION_FILES = [
    ".claude/CLAUDE.md", ".codex/AGENTS.md", ".gemini/GEMINI.md", ".config/opencode/AGENTS.md",
]
SKILL_DIRS_HOME = [
    ".claude/skills", ".codex/skills", ".agents/skills", ".gemini/skills", ".copilot/skills",
    ".cursor/skills", ".config/opencode/skills",
]
SKILL_DIRS_PROJECT = [".claude/skills", ".agents/skills", ".codex/skills", ".github/skills", ".cursor/skills", ".gemini/skills"]


def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return {}, text
    meta = {}
    key = None
    for raw in m.group(1).splitlines():
        if re.match(r"^[A-Za-z_][\w-]*\s*:", raw):
            key, _, value = raw.partition(":")
            key = key.strip()
            meta[key] = value.strip().strip("'\"")
        elif key and raw.startswith((" ", "\t")):
            meta[key] = (meta[key] + " " + raw.strip()).strip()
    return meta, text[m.end():]


def _file_tokens(path):
    try:
        return approx_tokens(read_text(path))
    except OSError:
        return 0


def _imports(path):
    """Follow @path imports in CLAUDE.md-style files, one level deep."""
    found = []
    try:
        text = read_text(path)
    except OSError:
        return found
    base = os.path.dirname(path)
    for m in re.finditer(r"(?m)^\s*@(\S+)\s*$", text):
        target = os.path.expanduser(m.group(1))
        if not os.path.isabs(target):
            target = os.path.join(base, target)
        if os.path.isfile(target):
            found.append(target)
    return found


def _json_file(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def audit(project, home):
    rows = []  # (kind, label, tokens_per_turn, note)
    seen = set()

    def add_file(path, label, note="every turn"):
        real = os.path.realpath(path)
        if real in seen or not os.path.isfile(path):
            return
        seen.add(real)
        rows.append(("instructions", label, _file_tokens(path), note))
        for imp in _imports(path):
            add_file(imp, label + " -> @" + os.path.basename(imp))

    for rel in INSTRUCTION_FILES:
        p = os.path.join(project, rel)
        if os.path.isdir(p):
            for f in sorted(glob.glob(os.path.join(p, "*.md"))):
                add_file(f, os.path.relpath(f, project))
        else:
            add_file(p, rel)
    for f in sorted(glob.glob(os.path.join(project, ".cursor", "rules", "*.mdc"))):
        meta, _ = parse_frontmatter(read_text(f))
        always = str(meta.get("alwaysApply", "")).lower() == "true"
        add_file(f, os.path.relpath(f, project), "every turn" if always else "when matched")
    for f in sorted(glob.glob(os.path.join(project, ".windsurf", "rules", "*.md"))):
        add_file(f, os.path.relpath(f, project))
    for rel in HOME_INSTRUCTION_FILES:
        add_file(os.path.join(home, rel), "~/" + rel)

    skills = []
    skill_paths = [os.path.join(home, d) for d in SKILL_DIRS_HOME] + [os.path.join(project, d) for d in SKILL_DIRS_PROJECT]
    for d in skill_paths:
        for f in sorted(glob.glob(os.path.join(d, "*", "SKILL.md"))):
            real = os.path.realpath(f)
            if real in seen:
                continue
            seen.add(real)
            text = read_text(f)
            meta, body = parse_frontmatter(text)
            listing = approx_tokens(meta.get("name", "") + " " + meta.get("description", "") + " " + meta.get("when_to_use", ""))
            if str(meta.get("disable-model-invocation", "")).lower() == "true":
                listing = 0
            skills.append((os.path.relpath(os.path.dirname(f), home) if f.startswith(home) else os.path.dirname(f),
                           listing, approx_tokens(body)))
    for path, listing, body in skills:
        rows.append(("skill", path, listing, "listing every turn; body {} when used".format(fmt_int(body))))

    servers = []
    cj = _json_file(os.path.join(home, ".claude.json")) or {}
    for name in (cj.get("mcpServers") or {}):
        servers.append(("~/.claude.json", name))
    proj_entry = (cj.get("projects") or {}).get(os.path.realpath(project)) or {}
    for name in (proj_entry.get("mcpServers") or {}):
        servers.append(("~/.claude.json (this project)", name))
    for rel, label in ((".mcp.json", ".mcp.json"),):
        data = _json_file(os.path.join(project, rel)) or {}
        for name in (data.get("mcpServers") or {}):
            servers.append((label, name))
    for rel, label in ((".gemini/settings.json", "~/.gemini/settings.json"), (".cursor/mcp.json", "~/.cursor/mcp.json")):
        data = _json_file(os.path.join(home, rel)) or {}
        for name in (data.get("mcpServers") or {}):
            servers.append((label, name))
    codex = os.path.join(home, ".codex", "config.toml")
    if os.path.isfile(codex):
        for m in re.finditer(r"(?m)^\[mcp_servers\.([^\]]+)\]", read_text(codex)):
            servers.append(("~/.codex/config.toml", m.group(1).strip('"')))

    fixes = []
    for kind, label, tokens, note in rows:
        if kind == "instructions" and note == "every turn" and tokens > 2000:
            fixes.append("Trim {} (~{} tokens on every turn). Keep essentials; move workflows into skills, which load only when used.".format(label, fmt_int(tokens)))
    listing_total = sum(s[1] for s in skills)
    if listing_total > 3000 or len(skills) > 25:
        fixes.append("{} skills add ~{} tokens of descriptions to every turn. Remove or disable the ones you don't use.".format(len(skills), fmt_int(listing_total)))
    if len(servers) > 3:
        fixes.append("{} MCP servers configured ({}). Disable the ones this project doesn't need; prefer CLIs such as gh.".format(
            len(servers), ", ".join(sorted(set(n for _, n in servers)))[:200]))
    per_turn = sum(t for k, _, t, n in rows if n.startswith("every turn") or k == "skill")
    return {"rows": rows, "servers": servers, "fixes": fixes, "per_turn_tokens": per_turn}


# --------------------------------------------------------------------------- free models


class ProviderError(Exception):
    pass


def http_json(method, url, headers=None, payload=None, timeout=60.0):
    """Small JSON HTTP helper. Tests replace this function."""
    data = None
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:  # pragma: no cover - best effort
            pass
        raise ProviderError("HTTP {} from {}: {}".format(exc.code, url.split("?")[0], detail))
    except (urllib.error.URLError, OSError) as exc:
        raise ProviderError("cannot reach {}: {}".format(url.split("?")[0], getattr(exc, "reason", exc)))
    try:
        return json.loads(body) if body else {}
    except ValueError:
        raise ProviderError("bad JSON from {}".format(url.split("?")[0]))


def ollama_base():
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434").strip().rstrip("/")
    if not re.match(r"^https?://", host):
        host = "http://" + host
    return host.replace("://0.0.0.0", "://127.0.0.1")


PROVIDERS = {
    "ollama": {"base": None, "key_env": None, "model_env": "KANJOOS_OLLAMA_MODEL", "local": True},
    "openrouter": {"base": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY",
                   "model_env": "KANJOOS_OPENROUTER_MODEL", "local": False},
    "gemini": {"base": "https://generativelanguage.googleapis.com/v1beta/openai", "key_env": "GEMINI_API_KEY",
               "model_env": "KANJOOS_GEMINI_MODEL", "local": False},
    "groq": {"base": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY",
             "model_env": "KANJOOS_GROQ_MODEL", "local": False},
}
AUTO_ORDER = ["ollama", "openrouter", "gemini", "groq"]


def provider_key(name):
    env = PROVIDERS[name]["key_env"]
    if not env:
        return None
    key = os.environ.get(env, "").strip()
    if not key and name == "gemini":
        key = os.environ.get("GOOGLE_API_KEY", "").strip()
    return key or None


def provider_base(name):
    return ollama_base() + "/v1" if name == "ollama" else PROVIDERS[name]["base"]


def provider_status(name):
    """Return (available, detail) without spending any model requests."""
    if name == "ollama":
        try:
            tags = http_json("GET", ollama_base() + "/api/tags", timeout=1.5)
        except ProviderError:
            return False, "not running (install from ollama.com, then: ollama serve)"
        models = [m.get("name") for m in tags.get("models", []) if m.get("name")]
        if not models:
            return False, "running, but no models pulled (try: ollama pull qwen3:4b)"
        return True, "running, {} model(s): {}".format(len(models), ", ".join(models[:4]))
    if provider_key(name):
        return True, "key set"
    env = PROVIDERS[name]["key_env"]
    return False, "no key (set {})".format(env)


def _headers(name):
    h = {}
    key = provider_key(name)
    if key:
        h["Authorization"] = "Bearer " + key
    if name == "openrouter":
        h["HTTP-Referer"] = "https://github.com/creativeusthad/kanjoos"
        h["X-Title"] = "kanjoos"
    return h


def candidate_models(name, timeout=20.0):
    """Models to try for a provider, best first. Honors KANJOOS_<PROVIDER>_MODEL."""
    pinned = os.environ.get(PROVIDERS[name]["model_env"], "").strip()
    if pinned:
        return [pinned]
    if name == "ollama":
        tags = http_json("GET", ollama_base() + "/api/tags", timeout=timeout)
        names = [m.get("name") for m in tags.get("models", []) if m.get("name")]
        names = [n for n in names if "embed" not in n.lower()]
        return names[:3]
    data = http_json("GET", provider_base(name) + "/models", headers=_headers(name), timeout=timeout)
    items = data.get("data") or data.get("models") or []
    if name == "openrouter":
        free = [m for m in items if str(m.get("id", "")).endswith(":free")]
        free.sort(key=lambda m: -(m.get("context_length") or 0))
        return [m["id"] for m in free[:3]]
    ids = [str(m.get("id") or m.get("name") or "") for m in items]
    ids = [i[len("models/"):] if i.startswith("models/") else i for i in ids if i]
    skip = ("whisper", "tts", "guard", "embed", "image", "audio", "live", "vision-preview", "transcribe")
    ids = [i for i in ids if not any(s in i.lower() for s in skip)]
    if name == "gemini":
        flash = [i for i in ids if "flash" in i]
        flash.sort(key=lambda i: (0 if i.endswith("flash-latest") else 1, [-ord(c) for c in i]))
        return (flash or ["gemini-flash-latest"])[:3]
    if name == "groq":
        prefs = ["llama-3.3-70b", "gpt-oss-120b", "qwen", "llama", "gpt-oss"]
        ranked = sorted(ids, key=lambda i: next((n for n, p in enumerate(prefs) if p in i), len(prefs)))
        return ranked[:3]
    return ids[:3]


THINK_RE = re.compile(r"<think>.*?</think>\s*", re.S)


def chat(name, model, messages, max_tokens, timeout):
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.2}
    data = http_json("POST", provider_base(name) + "/chat/completions", headers=_headers(name), payload=payload, timeout=timeout)
    try:
        content = data["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ProviderError("unexpected reply shape from {}".format(name))
    content = THINK_RE.sub("", content).strip()
    if not content:
        raise ProviderError("empty reply from {} / {}".format(name, model))
    return content


def split_chunks(text, size):
    if len(text) <= size:
        return [text] if text else []
    chunks, current, length = [], [], 0
    for line in text.splitlines(True):
        while len(line) > size:  # a single huge line
            if current:
                chunks.append("".join(current))
                current, length = [], 0
            chunks.append(line[:size])
            line = line[size:]
        if length + len(line) > size and current:
            chunks.append("".join(current))
            current, length = [], 0
        current.append(line)
        length += len(line)
    if current:
        chunks.append("".join(current))
    return chunks


SYSTEM = ("You do one step of a larger job for another AI agent. Be concise and factual. "
          "Use only the given text; never invent details. Keep exact names, numbers, paths and error messages.")
NOTHING = "NOTHING RELEVANT"


def run_job(name, model, task, text, chunk_chars, max_tokens, timeout, calls):
    def call(prompt):
        calls.append(1)
        return chat(name, model, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}], max_tokens, timeout)

    chunks = split_chunks(text, chunk_chars)
    if len(chunks) <= 1:
        body = "Task: {}".format(task)
        if chunks:
            body += "\n\n<input>\n{}\n</input>".format(chunks[0])
        return call(body)
    notes = []
    for i, chunk in enumerate(chunks, 1):
        part = call("Task: {}\n\nThis is part {} of {} of the input. Do the task for this part only. "
                    "If nothing here is relevant, reply exactly: {}\n\n<input>\n{}\n</input>".format(task, i, len(chunks), NOTHING, chunk))
        if NOTHING not in part[:40]:
            notes.append("[part {}]\n{}".format(i, part))
    if not notes:
        return "Nothing relevant to the task was found in the input."
    merged = "\n\n".join(notes)
    while len(merged) > chunk_chars and len(notes) > 1:
        groups = split_chunks(merged, chunk_chars)
        notes = [call("Task: {}\n\nCondense these partial notes without losing facts that matter for the task.\n\n{}".format(task, g)) for g in groups]
        merged = "\n\n".join(notes)
    return call("Task: {}\n\nBelow are notes from {} parts of one large input. Merge them into one final answer for the task. "
                "Remove duplicates. Be concise.\n\n{}".format(task, len(chunks), merged))


def plan_providers(choice, local_only):
    if choice and choice != "auto":
        if choice not in PROVIDERS:
            raise SystemExit("unknown provider: {} (choose from {})".format(choice, ", ".join(AUTO_ORDER)))
        if local_only and not PROVIDERS[choice]["local"]:
            raise SystemExit("--local-only allows only ollama")
        return [choice]
    order = ["ollama"] if local_only else list(AUTO_ORDER)
    return [p for p in order if provider_status(p)[0]]


def gather_input(files):
    parts = []
    for f in files or []:
        if not os.path.isfile(f):
            raise SystemExit("no such file: {}".format(f))
        if is_binary(f):
            raise SystemExit("{} looks binary; extract its text first".format(f))
        parts.append("=== file: {} ===\n{}".format(os.path.basename(f), read_text(f)) if len(files) > 1 else read_text(f))
    if not files:
        try:
            if sys.stdin is not None and not sys.stdin.isatty():
                parts.append(sys.stdin.read())
        except (OSError, ValueError):  # closed or unreadable stdin: no piped input
            pass
    return "\n\n".join(p for p in parts if p)


def cmd_ask(args):
    text = gather_input(args.file)
    chunks = split_chunks(text, args.chunk_chars)
    calls_needed = len(chunks) + (1 if len(chunks) > 1 else 0)
    if len(chunks) > args.max_chunks:
        raise SystemExit("input splits into {} chunks (limit {}). Narrow it first (grep, outline), "
                         "raise --chunk-chars, or pass --max-chunks {}.".format(len(chunks), args.max_chunks, len(chunks)))
    providers = plan_providers(args.provider, args.local_only)
    if args.dry_run:
        print("input: {} chars, ~{} tokens, {} chunk(s), about {} request(s)".format(
            fmt_int(len(text)), fmt_int(approx_tokens(text)), len(chunks), calls_needed))
        print("providers to try: {}".format(", ".join(providers) or "none reachable"))
        return 0
    if not providers:
        sys.stderr.write("[kanjoos] no free model provider is reachable. Run `kanjoos.py providers` for setup hints.\n")
        return 2
    errors = []
    for name in providers:
        try:
            models = [args.model] if args.model else candidate_models(name, timeout=min(args.timeout, 20))
        except ProviderError as exc:
            errors.append("{}: {}".format(name, exc))
            continue
        for model in models:
            calls = []
            started = time.time()
            try:
                answer = run_job(name, model, args.task, text, args.chunk_chars, args.max_tokens, args.timeout, calls)
            except ProviderError as exc:
                errors.append("{} / {}: {}".format(name, model, exc))
                continue
            sys.stdout.write(answer.rstrip() + "\n")
            saved = approx_tokens(text) - approx_tokens(answer)
            sys.stderr.write("[kanjoos] {} / {}: {} request(s), {:.1f}s; ~{} input tokens kept out of the main context\n".format(
                name, model, len(calls), time.time() - started, fmt_int(max(saved, 0))))
            return 0
    sys.stderr.write("[kanjoos] every provider failed:\n  " + "\n  ".join(errors) + "\n")
    return 2


# --------------------------------------------------------------------------- CLI


def cmd_peek(args):
    for p in args.paths:
        print(peek_path(p))
    return 0


def cmd_outline(args):
    for p in args.paths:
        if len(args.paths) > 1:
            print("== {} ==".format(p))
        if not os.path.isfile(p):
            print("{}: not a file".format(p))
            continue
        if is_binary(p):
            print("{}: binary file".format(p))
            continue
        text = read_text(p)
        for line in outline_text(p, text, args.max, args.log):
            print(line)
    return 0


def cmd_audit(args):
    project = os.path.abspath(args.project)
    home = os.path.abspath(os.path.expanduser(args.home))
    result = audit(project, home)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print("kanjoos audit  (project: {})".format(project))
    print("")
    if result["rows"]:
        print("{:<14} {:>8}  {}".format("kind", "tokens", "what (when it loads)"))
        for kind, label, tokens, note in sorted(result["rows"], key=lambda r: -r[2]):
            print("{:<14} {:>8}  {} ({})".format(kind, fmt_int(tokens), label, note))
    else:
        print("No instruction files or skills found.")
    if result["servers"]:
        print("")
        print("MCP servers: " + ", ".join("{} [{}]".format(n, s) for s, n in result["servers"]))
    print("")
    print("~{} tokens of instructions and skill listings ride along on every turn (estimate).".format(fmt_int(result["per_turn_tokens"])))
    print("")
    if result["fixes"]:
        print("Top fixes:")
        for i, fix in enumerate(result["fixes"][:3], 1):
            print("  {}. {}".format(i, fix))
    else:
        print("Lean already. Nothing big to trim.")
    return 0


def cmd_providers(args):
    rows = []
    for name in AUTO_ORDER:
        ok, detail = provider_status(name)
        rows.append({"provider": name, "available": ok, "detail": detail, "local": PROVIDERS[name]["local"]})
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print("{:<11} {:<4} {}{}".format(r["provider"], "yes" if r["available"] else "no", r["detail"],
                                             "  [local, private]" if r["local"] else ""))
        if not any(r["available"] for r in rows):
            print("\nNothing reachable. See references/free-models.md for setup.")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="kanjoos.py", description="Token-saving helpers for AI agents.")
    p.add_argument("--version", action="version", version="kanjoos " + VERSION)
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("peek", help="size and token estimate before reading")
    s.add_argument("paths", nargs="+")
    s.set_defaults(func=cmd_peek)

    s = sub.add_parser("outline", help="structure with line numbers (headings, functions, keys, log errors)")
    s.add_argument("paths", nargs="+")
    s.add_argument("--max", type=int, default=80, help="max entries (default 80)")
    s.add_argument("--log", action="store_true", help="treat the file as a log")
    s.set_defaults(func=cmd_outline)

    s = sub.add_parser("audit", help="what loads on every turn")
    s.add_argument("--project", default=".")
    s.add_argument("--home", default="~")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_audit)

    s = sub.add_parser("providers", help="which free model providers are reachable")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_providers)

    s = sub.add_parser("ask", help="send bulk work to a free model")
    s.add_argument("task", help="what to do with the input")
    s.add_argument("--file", action="append", help="input file (repeatable); stdin also works")
    s.add_argument("--provider", default="auto", help="auto, ollama, openrouter, gemini or groq")
    s.add_argument("--model", help="model id for the chosen provider")
    s.add_argument("--local-only", action="store_true", help="only use local Ollama (for private data)")
    s.add_argument("--chunk-chars", type=int, default=24000)
    s.add_argument("--max-chunks", type=int, default=12)
    s.add_argument("--max-tokens", type=int, default=1200, help="max answer tokens per request")
    s.add_argument("--timeout", type=float, default=120.0)
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_ask)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
