"""Checks the skill against the Agent Skills spec and the claude.ai upload rules,
and keeps its own token cost in check."""

import os
import re
import subprocess
import sys
import zipfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, "skills", "kanjoos")
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
import kanjoos as k  # noqa: E402

ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def load():
    with open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    assert m, "SKILL.md needs YAML frontmatter"
    return yaml.safe_load(m.group(1)), m.group(2), text


def test_frontmatter_follows_spec():
    meta, _, _ = load()
    assert set(meta) <= ALLOWED_KEYS, "keys outside the cross-platform set break claude.ai uploads"
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", meta["name"]) and len(meta["name"]) <= 64
    assert meta["name"] == os.path.basename(SKILL_DIR), "folder name must match name"
    assert "claude" not in meta["name"] and "anthropic" not in meta["name"]
    assert 50 <= len(meta["description"]) <= 1024
    assert "<" not in meta["description"] and ">" not in meta["description"]
    assert len(meta.get("compatibility", "")) <= 500


def test_always_loaded_cost_is_small():
    meta, _, _ = load()
    listing = k.approx_tokens(meta["name"] + " " + meta["description"])
    assert listing <= 130, "the description rides along on every turn; keep it short (now ~%d tokens)" % listing


def test_body_cost_is_capped():
    _, body, text = load()
    assert len(text.splitlines()) < 500
    assert k.approx_tokens(body) <= 1100, "SKILL.md body is ~%d tokens; move detail to references/" % k.approx_tokens(body)


def test_referenced_files_exist():
    _, body, _ = load()
    for rel in re.findall(r"`((?:references|scripts)/[\w./-]+)`", body):
        assert os.path.exists(os.path.join(SKILL_DIR, rel)), rel


def test_script_commands_in_skill_exist():
    _, body, _ = load()
    help_text = subprocess.run([sys.executable, os.path.join(SKILL_DIR, "scripts", "kanjoos.py"), "--help"],
                               capture_output=True, text=True).stdout
    for cmd in set(re.findall(r"kanjoos\.py (\w+)", body)):
        assert cmd in help_text, cmd


def test_package_layout_for_claude_apps(tmp_path):
    """claude.ai wants a zip whose top level is the skill folder."""
    out = tmp_path / "kanjoos.skill"
    with zipfile.ZipFile(out, "w") as z:
        for root, _, files in os.walk(SKILL_DIR):
            for f in files:
                if "__pycache__" in root:
                    continue
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, os.path.dirname(SKILL_DIR)))
    names = zipfile.ZipFile(out).namelist()
    assert "kanjoos/SKILL.md" in names
    assert all(n.startswith("kanjoos/") for n in names)
