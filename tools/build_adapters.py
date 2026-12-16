#!/usr/bin/env python3
"""Generate every adapter in adapters/ from the two sources in adapters/_source/.

Run after editing a source file:  python tools/build_adapters.py
CI runs:                          python tools/build_adapters.py --check
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "adapters", "_source")
STAMP = "<!-- kanjoos core rules v1 · https://github.com/creativeusthad/kanjoos -->"


def load(name):
    with open(os.path.join(SRC, name), "r", encoding="utf-8") as fh:
        return fh.read().strip() + "\n"


def outputs():
    core = load("core.md")
    chat = load("chat.md")
    plain = STAMP + "\n" + core
    return {
        "adapters/AGENTS.md": plain,
        "adapters/CLAUDE.md": plain,
        "adapters/GEMINI.md": plain,
        "adapters/copilot-instructions.md": plain,
        "adapters/cline/kanjoos.md": plain,
        "adapters/cursor/kanjoos.mdc": "---\ndescription: kanjoos token-saving rules\nalwaysApply: true\n---\n\n" + plain,
        "adapters/windsurf/kanjoos.md": "---\ntrigger: always_on\n---\n\n" + plain,
        "adapters/chat-instructions.txt": chat,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if any adapter is out of date")
    args = parser.parse_args()
    stale = []
    for rel, content in outputs().items():
        path = os.path.join(ROOT, rel)
        current = None
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                current = fh.read()
        if current == content:
            continue
        if args.check:
            stale.append(rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print("wrote " + rel)
    if stale:
        print("out of date: " + ", ".join(stale) + "\nrun: python tools/build_adapters.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
