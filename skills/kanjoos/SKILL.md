---
name: kanjoos
description: Cut token and credit usage in Claude, Claude Code and any AI agent. Read only what is needed, answer lean, use the cheapest model that fits, keep sessions short, and hand bulk grunt work to free models (Ollama, OpenRouter, Gemini, Groq). Use whenever tokens, credits, usage limits, cost or "kanjoos" come up; before reading a big file, log or web page; for bulk summarizing, classifying or extracting; and in long agent sessions.
license: MIT
compatibility: Any Agent Skills client. scripts/kanjoos.py needs Python 3.8+, standard library only. Free-model calls need network access to the provider or a local Ollama.
metadata:
  version: 1.0.0
  author: Junaid Ahmed (Creative Usthad)
  homepage: https://github.com/creativeusthad/kanjoos
---

# kanjoos

*Kanjoos* (Hindi/Urdu): a miser. Spend tokens like your own money, but never pay twice by being wrong.

How the bill works: every turn and every tool call re-sends the whole context, including each file and tool result already in it. So a big read is paid again on every later step, and so is every extra step. Output and thinking cost about 5x more per token than input. A wrong answer costs most, because the redo re-sends everything.

## 1. Read less

- If you know what you're looking for, grep for it directly and read only the matching lines.
- If you don't know a big file's shape, run `python scripts/kanjoos.py outline FILE` once: headings, functions, JSON keys, or a log's distinct errors, with line numbers. `kanjoos.py peek FILE` gives size and a token estimate.
- Reading less must not mean missing evidence. For a failure, also check what changed just before the first error (deploys, config, restarts); `outline` lists these for logs.
- Don't re-read unchanged files already in context.
- Trim output at the source (`| tail -50`, `grep -m 20`, quiet flags). Skip lockfiles and generated, minified or base64 content.
- If a search snippet answers it, don't fetch the page. Prefer a CLI to an MCP tool that does the same job.

## 2. Say less

- Answer first. No preamble, no restating the question, no recap, no closing offer.
- Explanations: the core idea, one example, and what to do. About 150 words is usually enough. Leave out side topics the user didn't ask about.
- Code changes: show the diff or the changed lines, never the whole file again.
- Keep sentences plain and complete; cryptic answers cause follow-up questions, which cost more. Don't narrate tool calls.

## 3. Act less

- Fewer, bigger steps: combine related shell commands into one call, and run independent calls together.
- Plan multi-step work briefly before exploring. After the same failure twice, change approach.
- Ask a clarifying question only when a wrong guess would be expensive to redo.
- Don't start subagents for small jobs; each pays for its own context.

## 4. Hand grunt work to a free model

For bulk, low-judgment steps (summarize a long log, transcript or document; tag many rows; extract fields; rough translation):

```bash
python scripts/kanjoos.py ask "List each distinct error and its likely cause" --file big.log
cat reviews.txt | python scripts/kanjoos.py ask "Group into at most 8 themes"
```

Only the short answer enters context; `kanjoos.py providers` shows what is reachable. Private material (client files, personal data, secrets) goes only to local Ollama (`--local-only`) unless the user says remote is fine, because free remote tiers may log prompts. Free models are weaker, so spot-check what matters and keep judgment and final answers with the main model. If nothing is reachable, skip this section. Setup and limits: `references/free-models.md`.

## 5. Use the cheapest brain that fits

A skill usually can't switch models, so when a cheaper setting fits, tell the user once, in one line: smallest model (Haiku) or low effort for lookups and small edits, mid model (Sonnet) for everyday work, largest model or high effort only for hard reasoning. In Claude Code, give searches and noisy runs to a subagent on `model: haiku`.

## 6. Keep sessions short

When a chat runs long (about 30 turns, or piles of file and tool output) or the topic changes, offer a handoff: at most 150 words with goal, decisions, current state, next step and key paths, to paste into a fresh chat. In Claude Code: `/clear`, or `/compact <what to keep>`. Reused documents belong in a Project, where they are cached and count less. Tips per app: `references/playbook.md`.

## Don't be stingy with

Safety warnings, numbers and their conditions, legal or medical caveats, complete code the user will run, and detail the user asked for.

## Commands

- "kanjoos audit": run `python scripts/kanjoos.py audit` and report the top three fixes.
- "kanjoos handoff": write the handoff summary now.
- "kanjoos off": drop these rules for the rest of the chat.
