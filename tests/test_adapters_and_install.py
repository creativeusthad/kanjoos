import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "kanjoos", "scripts"))
import kanjoos as k  # noqa: E402


def test_adapters_are_in_sync():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_adapters.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_always_on_rules_are_tiny():
    with open(os.path.join(ROOT, "adapters", "AGENTS.md"), encoding="utf-8") as fh:
        assert k.approx_tokens(fh.read()) <= 260


def test_chat_instructions_fit_custom_instruction_boxes():
    with open(os.path.join(ROOT, "adapters", "chat-instructions.txt"), encoding="utf-8") as fh:
        text = fh.read()
    assert len(text) <= 1500  # ChatGPT's custom instructions field limit


def test_cursor_rule_is_always_on():
    with open(os.path.join(ROOT, "adapters", "cursor", "kanjoos.mdc"), encoding="utf-8") as fh:
        assert "alwaysApply: true" in fh.read()


def test_plugin_manifests():
    with open(os.path.join(ROOT, ".claude-plugin", "plugin.json")) as fh:
        plugin = json.load(fh)
    with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json")) as fh:
        market = json.load(fh)
    assert plugin["name"] == "kanjoos" == market["plugins"][0]["name"]
    assert market["plugins"][0]["source"] == "./"
    assert os.path.isfile(os.path.join(ROOT, "skills", "kanjoos", "SKILL.md"))


def _install(home, *args):
    env = dict(os.environ, HOME=str(home))
    return subprocess.run(["bash", os.path.join(ROOT, "install.sh")] + list(args), capture_output=True, text=True, env=env, timeout=60)


def test_install_detects_agents(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".codex").mkdir()
    r = _install(tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / ".claude" / "skills" / "kanjoos" / "SKILL.md").is_file()
    assert (tmp_path / ".codex" / "skills" / "kanjoos" / "scripts" / "kanjoos.py").is_file()
    assert not (tmp_path / ".gemini").exists()


def test_install_specific_agent_and_reinstall(tmp_path):
    assert _install(tmp_path, "--agent", "gemini").returncode == 0
    marker = tmp_path / ".gemini" / "skills" / "kanjoos" / "old.txt"
    marker.write_text("stale")
    assert _install(tmp_path, "--agent", "gemini").returncode == 0
    assert not marker.exists()  # a reinstall replaces the folder cleanly


def test_install_dry_run_changes_nothing(tmp_path):
    r = _install(tmp_path, "--all", "--dry-run")
    assert r.returncode == 0 and "would run" in r.stdout
    assert not (tmp_path / ".claude").exists()


def test_install_no_agents_and_bad_agent(tmp_path):
    assert _install(tmp_path).returncode == 1
    assert _install(tmp_path, "--agent", "nope").returncode == 1


def test_uninstall(tmp_path):
    (tmp_path / ".claude").mkdir()
    _install(tmp_path)
    r = _install(tmp_path, "--uninstall")
    assert r.returncode == 0
    assert not (tmp_path / ".claude" / "skills" / "kanjoos").exists()
