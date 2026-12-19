# Changelog

## Unreleased

- README: demo GIF of `outline` on the 3 MB log, a quick start near the top, and results that lead with the big-file savings.
- `tools/make_demo_gif.py` to rebuild the demo GIF.

## 1.0.1 (2026-12-16)

- `outline` keeps every top-level section of a long Markdown document visible and hides deeper headings instead of cutting off the end.
- New benchmark case: answer a question from a 59 KB handbook.
- Round 2 benchmark with cost estimates at Sonnet API rates: 36% fewer words, 22% less context, 30% faster, 8% cheaper across four tasks, 14/14 checks.

## 1.0.0 (2026-12-16)

- First release: the kanjoos skill (read less, say less, act less, free-model offload, cheapest model, short sessions).
- `kanjoos.py` with `peek`, `outline` (Markdown, Python, JS/TS, JSON, CSV, YAML and logs with distinct errors and change events), `audit`, `providers` and `ask` (Ollama, OpenRouter free, Gemini, Groq, with map-reduce and fallback).
- Always-on adapters for AGENTS.md, CLAUDE.md, GEMINI.md, Cursor, Windsurf, Cline, Copilot and chat apps.
- Claude Code plugin marketplace, `install.sh` for 7 agent folders, `.skill` package for Claude apps.
- Benchmark on three tasks with Claude Sonnet: 40% fewer words in replies, 10/10 checks.
