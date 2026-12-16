import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "kanjoos", "scripts", "kanjoos.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
sys.path.insert(0, os.path.join(ROOT, "evals", "find-root-cause-in-big-log"))

import kanjoos as k  # noqa: E402
import make_log  # noqa: E402


def run(*args, stdin=None, env=None):
    e = dict(os.environ)
    for var in ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
        e.pop(var, None)
    e["OLLAMA_HOST"] = "127.0.0.1:9"  # nothing listens here
    if env:
        e.update(env)
    return subprocess.run([sys.executable, SCRIPT] + list(args), input=stdin, capture_output=True, text=True, env=e, timeout=60)


# ---------------------------------------------------------------- tokens


def test_approx_tokens_ascii_and_non_ascii():
    assert k.approx_tokens("") == 0
    assert k.approx_tokens("abcd" * 100) == 100
    assert k.approx_tokens("മലയാളം") == 6  # non-Latin scripts count ~1 token per character


# ---------------------------------------------------------------- peek


def test_peek_small_file_says_read_whole(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hello\nworld\n")
    out = run("peek", str(f)).stdout
    assert "2 lines" in out and "fine to read whole" in out


def test_peek_big_file_says_dont_read(tmp_path):
    f = tmp_path / "big.txt"
    f.write_text("x" * 200000)
    out = run("peek", str(f)).stdout
    assert "too big to read" in out


def test_peek_binary_and_missing(tmp_path):
    b = tmp_path / "img.png"
    b.write_bytes(b"\x89PNG\x00\x00\x01")
    out = run("peek", str(b), str(tmp_path / "nope.txt")).stdout
    assert "binary" in out and "missing" in out


def test_peek_directory_lists_largest(tmp_path):
    (tmp_path / "small.txt").write_text("a")
    (tmp_path / "large.txt").write_text("b" * 5000)
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "skip.js").write_text("c" * 99999)
    out = run("peek", str(tmp_path)).stdout
    assert "2 files" in out and "large.txt" in out and "skip.js" not in out


# ---------------------------------------------------------------- outline


def test_outline_markdown_ignores_code_fences(tmp_path):
    f = tmp_path / "doc.md"
    f.write_text("# Title\ntext\n```bash\n# not a heading\n```\n## Part two\n")
    out = run("outline", str(f)).stdout
    assert "L1" in out and "# Title" in out and "## Part two" in out and "not a heading" not in out


def test_outline_markdown_long_doc_keeps_top_sections(tmp_path):
    f = tmp_path / "big.md"
    parts = []
    for i in range(1, 51):
        parts.append("## %d. Section %d\n" % (i, i))
        for j in range(3):
            parts.append("### Sub %d.%d\ntext\n" % (i, j))
    f.write_text("# Handbook\n" + "".join(parts))
    out = run("outline", str(f)).stdout
    assert "## 50. Section 50" in out  # late top-level sections are not cut off
    assert "deeper headings hidden" in out and "### Sub" not in out


def test_outline_python(tmp_path):
    f = tmp_path / "m.py"
    f.write_text("import os\n\nclass Cart:\n    def total(self):\n        pass\n\nasync def fetch():\n    pass\n")
    out = run("outline", str(f)).stdout
    assert "L3" in out and "class Cart" in out and "def total" in out and "async def fetch" in out


def test_outline_javascript(tmp_path):
    f = tmp_path / "m.ts"
    f.write_text("export function a() {}\nconst b = async (x) => x\nclass C {}\nexport default function D() {}\nlet z = 1\n")
    out = run("outline", str(f)).stdout
    assert "function a" in out and "const b" in out and "class C" in out and "function D" in out and "let z" not in out


def test_outline_json_keys(tmp_path):
    f = tmp_path / "pkg.json"
    f.write_text(json.dumps({"name": "x", "dependencies": {"a": "1", "b": "2"}}))
    out = run("outline", str(f)).stdout
    assert "2 keys" in out and "dependencies: dict" in out


def test_outline_csv(tmp_path):
    f = tmp_path / "t.csv"
    f.write_text("id,name\n1,a\n2,b\n")
    out = run("outline", str(f)).stdout
    assert "2 rows" in out and "header: id,name" in out


def test_outline_log_finds_buried_root_cause(tmp_path):
    f = tmp_path / "server.log"
    make_log.make(str(f), lines=20000)
    out = run("outline", str(f)).stdout
    assert "too many clients already" in out
    assert "nightly-export" in out
    assert "x1 " in out  # the final job failure appears once
    # the deploy that caused it is an INFO line, so it must show up under changes
    assert "DB_POOL_SIZE 20 -> 200" in out and "last change before the first problem" in out
    # the outline is tiny compared with the log
    assert k.approx_tokens(out) < k.approx_tokens(f.read_text()) / 500


def test_outline_detects_log_in_txt(tmp_path):
    f = tmp_path / "output.txt"
    f.write_text("\n".join("2026-01-01 10:00:%02d INFO ok" % i for i in range(30)) + "\n2026-01-01 10:01:00 ERROR boom 42\n")
    out = run("outline", str(f)).stdout
    assert "distinct problems" in out and "boom" in out


def test_normalize_groups_variable_parts():
    a = k._normalize_log_line("2026-12-14T02:59:37.047Z ERROR timeout after 3000ms id=0xdeadbeef")
    b = k._normalize_log_line("2026-12-14T03:01:02.001Z ERROR timeout after 120ms id=0x1234")
    assert a == b


# ---------------------------------------------------------------- audit


def test_audit_flags_bloat(tmp_path):
    home = tmp_path / "home"
    proj = tmp_path / "proj"
    (home / ".claude").mkdir(parents=True)
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("rule line that goes on and on\n" * 400 + "@docs/extra.md\n")
    (proj / "docs").mkdir()
    (proj / "docs" / "extra.md").write_text("more\n" * 10)
    skills = home / ".claude" / "skills"
    for i in range(30):
        d = skills / ("s%02d" % i)
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: s%02d\ndescription: %s\n---\nbody\n" % (i, "word " * 100))
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {"a": {}, "b": {}, "c": {}}}))
    (proj / ".mcp.json").write_text(json.dumps({"mcpServers": {"d": {}, "e": {}}}))
    out = run("audit", "--project", str(proj), "--home", str(home)).stdout
    assert "Trim CLAUDE.md" in out
    assert "30 skills" in out
    assert "5 MCP servers" in out
    assert "@extra.md" in out
    data = json.loads(run("audit", "--project", str(proj), "--home", str(home), "--json").stdout)
    assert data["per_turn_tokens"] > 3000


def test_audit_clean_project(tmp_path):
    out = run("audit", "--project", str(tmp_path), "--home", str(tmp_path)).stdout
    assert "Lean already" in out


def test_audit_cursor_rules_respect_always_apply(tmp_path):
    rules = tmp_path / ".cursor" / "rules"
    rules.mkdir(parents=True)
    (rules / "a.mdc").write_text("---\nalwaysApply: true\n---\nx\n")
    (rules / "b.mdc").write_text("---\nalwaysApply: false\n---\ny\n")
    data = json.loads(run("audit", "--project", str(tmp_path), "--home", str(tmp_path / "h"), "--json").stdout)
    notes = {os.path.basename(r[1]): r[3] for r in data["rows"]}
    assert notes["a.mdc"] == "every turn" and notes["b.mdc"] == "when matched"


# ---------------------------------------------------------------- providers / ask (HTTP mocked)


class FakeHTTP:
    """Stands in for kanjoos.http_json and records every call."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, method, url, headers=None, payload=None, timeout=60.0):
        self.calls.append((method, url, headers or {}, payload))
        for key, handler in self.routes.items():
            if key in url:
                return handler(method, url, headers or {}, payload) if callable(handler) else handler
        raise k.ProviderError("no route for " + url)


def reply(text):
    return {"choices": [{"message": {"content": text}}]}


@pytest.fixture
def clean_env(monkeypatch):
    for var in ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
                "KANJOOS_OLLAMA_MODEL", "KANJOOS_OPENROUTER_MODEL", "KANJOOS_GEMINI_MODEL", "KANJOOS_GROQ_MODEL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:11434")
    return monkeypatch


def ask_args(**kw):
    base = dict(task="summarize", file=None, provider="auto", model=None, local_only=False,
                chunk_chars=24000, max_chunks=12, max_tokens=500, timeout=10.0, dry_run=False)
    base.update(kw)
    return type("A", (), base)()


def test_ollama_preferred_when_running(clean_env, tmp_path, capsys):
    f = tmp_path / "in.txt"
    f.write_text("some text")
    fake = FakeHTTP({
        "/api/tags": {"models": [{"name": "nomic-embed-text"}, {"name": "qwen3:4b"}]},
        "11434/v1/chat/completions": reply("<think>hmm</think>local answer"),
    })
    clean_env.setattr(k, "http_json", fake)
    assert k.cmd_ask(ask_args(file=[str(f)])) == 0
    out = capsys.readouterr()
    assert out.out.strip() == "local answer"  # think tags stripped
    chat_calls = [c for c in fake.calls if c[1].endswith("/chat/completions")]
    assert chat_calls[0][3]["model"] == "qwen3:4b"  # embedding model skipped
    assert "ollama / qwen3:4b" in out.err


def test_openrouter_picks_free_model_and_sends_key(clean_env, tmp_path, capsys):
    clean_env.setenv("OPENROUTER_API_KEY", "sk-test")
    models = {"data": [
        {"id": "paid/model", "context_length": 999999},
        {"id": "small/m:free", "context_length": 8000},
        {"id": "big/m:free", "context_length": 128000},
    ]}
    fake = FakeHTTP({
        "/api/tags": lambda *a: (_ for _ in ()).throw(k.ProviderError("down")),
        "openrouter.ai/api/v1/models": models,
        "openrouter.ai/api/v1/chat/completions": reply("remote answer"),
    })
    clean_env.setattr(k, "http_json", fake)
    assert k.cmd_ask(ask_args()) == 0
    chat = [c for c in fake.calls if c[1].endswith("/chat/completions")][0]
    assert chat[3]["model"] == "big/m:free"
    assert chat[2]["Authorization"] == "Bearer sk-test"
    assert chat[2]["X-Title"] == "kanjoos"
    assert "remote answer" in capsys.readouterr().out


def test_falls_back_to_next_provider_on_rate_limit(clean_env, capsys):
    clean_env.setenv("OPENROUTER_API_KEY", "a")
    clean_env.setenv("GROQ_API_KEY", "b")
    clean_env.setenv("KANJOOS_OPENROUTER_MODEL", "x:free")
    clean_env.setenv("KANJOOS_GROQ_MODEL", "llama")

    def limited(*a):
        raise k.ProviderError("HTTP 429 rate limited")

    fake = FakeHTTP({
        "/api/tags": limited,
        "openrouter.ai/api/v1/chat/completions": limited,
        "api.groq.com/openai/v1/chat/completions": reply("groq answer"),
    })
    clean_env.setattr(k, "http_json", fake)
    assert k.cmd_ask(ask_args()) == 0
    out = capsys.readouterr()
    assert "groq answer" in out.out and "groq / llama" in out.err


def test_local_only_never_calls_remote(clean_env, capsys):
    clean_env.setenv("OPENROUTER_API_KEY", "a")
    fake = FakeHTTP({"/api/tags": lambda *a: (_ for _ in ()).throw(k.ProviderError("down"))})
    clean_env.setattr(k, "http_json", fake)
    assert k.cmd_ask(ask_args(local_only=True)) == 2
    assert not any("openrouter" in c[1] for c in fake.calls)
    assert "no free model provider" in capsys.readouterr().err


def test_local_only_rejects_remote_provider(clean_env):
    with pytest.raises(SystemExit):
        k.plan_providers("groq", local_only=True)


def test_map_reduce_for_big_input(clean_env, capsys):
    clean_env.setenv("KANJOOS_OLLAMA_MODEL", "tiny")
    seen = []

    def chat_handler(method, url, headers, payload):
        prompt = payload["messages"][-1]["content"]
        seen.append(prompt)
        if "Merge them" in prompt:
            return reply("FINAL")
        if "part 2 of" in prompt:
            return reply("NOTHING RELEVANT")
        return reply("note")

    fake = FakeHTTP({"/api/tags": {"models": [{"name": "tiny"}]}, "/v1/chat/completions": chat_handler})
    clean_env.setattr(k, "http_json", fake)
    text = ("line of text\n" * 300)
    clean_env.setattr(k, "gather_input", lambda files: text)
    assert k.cmd_ask(ask_args(chunk_chars=1500)) == 0
    assert capsys.readouterr().out.strip() == "FINAL"
    parts = [p for p in seen if "This is part" in p]
    assert len(parts) == len(k.split_chunks(text, 1500))
    merge = [p for p in seen if "Merge them" in p][0]
    assert "[part 2]" not in merge  # irrelevant part dropped


def test_too_many_chunks_refused(clean_env):
    clean_env.setattr(k, "gather_input", lambda files: "x\n" * 10000)
    with pytest.raises(SystemExit) as exc:
        k.cmd_ask(ask_args(chunk_chars=100, max_chunks=5))
    assert "chunks" in str(exc.value)


def test_all_providers_fail_returns_2(clean_env, capsys):
    clean_env.setenv("GEMINI_API_KEY", "g")
    clean_env.setenv("KANJOOS_GEMINI_MODEL", "gemini-flash-latest")
    fake = FakeHTTP({
        "/api/tags": lambda *a: (_ for _ in ()).throw(k.ProviderError("down")),
        "generativelanguage": lambda *a: (_ for _ in ()).throw(k.ProviderError("HTTP 500")),
    })
    clean_env.setattr(k, "http_json", fake)
    assert k.cmd_ask(ask_args()) == 2
    assert "every provider failed" in capsys.readouterr().err


def test_gemini_and_groq_model_choice(clean_env):
    clean_env.setenv("GEMINI_API_KEY", "g")
    clean_env.setenv("GROQ_API_KEY", "q")
    fake = FakeHTTP({
        "generativelanguage.googleapis.com/v1beta/openai/models": {"data": [
            {"id": "models/gemini-2.5-pro"}, {"id": "models/gemini-2.5-flash"},
            {"id": "models/gemini-flash-latest"}, {"id": "models/gemini-2.5-flash-image"}]},
        "api.groq.com/openai/v1/models": {"data": [
            {"id": "whisper-large-v3"}, {"id": "llama-3.1-8b-instant"}, {"id": "llama-3.3-70b-versatile"}]},
    })
    clean_env.setattr(k, "http_json", fake)
    g = k.candidate_models("gemini")
    assert g[0] == "gemini-flash-latest" and "gemini-2.5-flash-image" not in g and "gemini-2.5-pro" not in g
    q = k.candidate_models("groq")
    assert q[0] == "llama-3.3-70b-versatile" and "whisper-large-v3" not in q


def test_google_api_key_fallback(clean_env):
    clean_env.setenv("GOOGLE_API_KEY", "x")
    assert k.provider_key("gemini") == "x"


def test_ollama_host_normalized(clean_env):
    clean_env.setenv("OLLAMA_HOST", "0.0.0.0:11434")
    assert k.ollama_base() == "http://127.0.0.1:11434"
    clean_env.setenv("OLLAMA_HOST", "https://gpu-box:8080/")
    assert k.ollama_base() == "https://gpu-box:8080"


def test_split_chunks_keeps_everything():
    text = "".join("line %d\n" % i for i in range(1000)) + "z" * 5000
    chunks = k.split_chunks(text, 700)
    assert "".join(chunks) == text and all(len(c) <= 700 for c in chunks)


def test_cli_dry_run_and_providers_without_network(tmp_path):
    f = tmp_path / "in.txt"
    f.write_text("abc\n" * 100)
    out = run("ask", "summarize", "--file", str(f), "--dry-run").stdout
    assert "1 chunk(s)" in out and "none reachable" in out
    prov = json.loads(run("providers", "--json").stdout)
    assert [p["provider"] for p in prov] == ["ollama", "openrouter", "gemini", "groq"]
    assert not any(p["available"] for p in prov)


def test_cli_ask_without_provider_exits_2_with_hint():
    r = run("ask", "summarize", stdin="hello")
    assert r.returncode == 2 and "providers" in r.stderr


def test_api_keys_never_printed(tmp_path):
    r = run("providers", env={"OPENROUTER_API_KEY": "sk-super-secret-123"})
    assert "sk-super-secret-123" not in r.stdout + r.stderr
    assert "key set" in r.stdout


def test_help_and_version():
    assert run("--version").stdout.strip().startswith("kanjoos ")
    assert "peek" in run().stdout
