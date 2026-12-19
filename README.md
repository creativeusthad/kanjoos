<p align="center">
  <img src="https://raw.githubusercontent.com/creativeusthad/kanjoos/main/assets/banner.png" alt="kanjoos: your AI agent, but stingy with tokens" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-3DDC97"></a>
  <a href="https://github.com/creativeusthad/kanjoos/actions/workflows/test.yml"><img alt="tests" src="https://github.com/creativeusthad/kanjoos/actions/workflows/test.yml/badge.svg"></a>
  <img alt="Agent Skills standard" src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-F4D35E">
  <img alt="no dependencies" src="https://img.shields.io/badge/dependencies-none-lightgrey">
</p>

**kanjoos** (Hindi/Urdu for *miser*) is an agent skill that makes Claude, Claude Code, Codex, Gemini CLI, Cursor, Copilot and other agents spend fewer tokens, so your usage limits and credits last longer.

<p align="center">
  <img src="assets/demo.gif" alt="kanjoos peek and outline on a 3 MB server log: 750,000 tokens down to the three distinct errors and the deploy that caused them" width="100%">
</p>

A 3 MB server log is about **750,000 tokens**. `kanjoos outline` hands your agent the part that matters in about **250**: the distinct errors, how often each one happened, and the deploy that came right before them.

## Quick start

```bash
# Claude Code
claude plugin marketplace add creativeusthad/kanjoos
claude plugin install kanjoos@kanjoos

# Codex, Gemini CLI, Cursor, Copilot and 40+ other agents
npx skills add creativeusthad/kanjoos
```

Then say **"kanjoos audit"** to see what your agent loads on every turn. Claude apps, chat apps and the every-agent installer are under [Install](#install).

## Why it works

Most token savers only make the agent *talk* less. But in a long session the big cost is what the agent **reads**: every turn re-sends the whole conversation, including every file and tool result already in it. kanjoos works on the whole bill:

| Lever | What the agent does |
|---|---|
| **Read less** | Greps before reading, reads line ranges, never re-reads, trims command output. `outline` turns a 3 MB log into ~250 tokens of distinct errors and recent changes. |
| **Say less** | Answer first, diffs instead of whole files, one example, no recap. Still in plain sentences, so you don't have to ask twice. |
| **Act less** | Fewer, bigger steps, because every tool call re-sends the context. Stops after the same failure twice. |
| **Free models do the grunt work** | Bulk summarizing, tagging and extraction go to **local Ollama, OpenRouter free models, Gemini or Groq**. Only the short answer comes back. |
| **Cheapest brain that fits** | Tells you when Haiku, Sonnet or low effort would do the job. |
| **Short sessions** | Offers a 150-word handoff so you can start a fresh chat without losing anything. |

It never trades away correctness, safety warnings or detail you asked for. Cheap and wrong costs more than right.

## Results

The biggest savings come from big files. The helper script does the heavy lifting without a model:

| | Raw | With kanjoos |
|---|---|---|
| Reading that 3 MB log | ~750,000 tokens | ~250 tokens (`outline`) |
| Skill cost when it loads | | ~1,200 tokens, once |
| Skill cost on every turn (description only) | | ~110 tokens |

In a full agent run, four tasks, Claude Sonnet 5.5, with and without the skill (one run each; prompts and graders in [`evals/`](evals)):

| | Without kanjoos | With kanjoos | Change |
|---|---|---|---|
| Words in replies | 1,193 | 759 | **−36%** |
| New material left in context | 23.0k tokens | 18.0k tokens | **−22%** |
| Time | 75 s | 53 s | **−30%** |
| Est. cost at API rates (what usage credits cost) | $0.337 | $0.309 | **−8%** |
| Checks passed | 13/14 | 14/14 | |

In the agent benchmark, the biggest win was the same 3 MB log (−36% cost). On a quick one-question task the skill can cost slightly more, because loading it is one extra step. It should pay off across a longer session, which we haven't measured yet. The full breakdown, the cost method and the earlier round are in [benchmarks/RESULTS.md](benchmarks/RESULTS.md).

## Install

**Claude Code** (plugin):

```bash
claude plugin marketplace add creativeusthad/kanjoos
claude plugin install kanjoos@kanjoos
```

**Codex, Gemini CLI, Cursor, Copilot, Cline, OpenCode and 40+ other agents**, using the open [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add creativeusthad/kanjoos
```

**Every agent on your machine at once** (macOS, Linux, WSL):

```bash
curl -fsSL https://raw.githubusercontent.com/creativeusthad/kanjoos/main/install.sh | bash
```

It copies the skill into `~/.claude/skills`, `~/.codex/skills`, `~/.gemini/skills`, `~/.copilot/skills`, `~/.cursor/skills`, `~/.config/opencode/skills` and `~/.agents/skills` for the agents it finds. Options: `--agent NAME`, `--all`, `--dry-run`, `--uninstall`.

**Claude apps (claude.ai, Desktop, mobile):** download `kanjoos.zip` from the [latest release](https://github.com/creativeusthad/kanjoos/releases/latest) and upload it in **Customize > Skills** ("+", then "Upload a skill"). Code execution must be on in Settings > Capabilities. Skills you enable there also load in Claude Code when you sign in with the same account.

**ChatGPT, Gemini, or any chat app:** paste [`adapters/chat-instructions.txt`](adapters/chat-instructions.txt) (under 800 characters) into your custom instructions or project instructions.

**Always-on rules for coding agents** (about 230 tokens): add the matching file from [`adapters/`](adapters) to your project: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/kanjoos.mdc`, `.windsurf/rules/kanjoos.md`, `.clinerules/kanjoos.md` or `.github/copilot-instructions.md`. The full skill still loads on demand.

## Use it

It triggers on its own when tokens, credits, limits or big files come up. You can also say:

- **"kanjoos audit"**: finds the instruction files, skills and MCP servers that load on every turn, and names the top three to trim.
- **"kanjoos handoff"**: writes a short summary to carry into a fresh chat.
- **"kanjoos off"**: back to normal for this chat.

The helper script works on its own too (Python 3.8+, no dependencies):

```bash
S=skills/kanjoos/scripts/kanjoos.py
python $S peek big.log src/                  # size and token estimate before reading
python $S outline big.log                    # distinct errors + what changed before them
python $S outline app.py                     # functions and classes with line numbers
python $S audit                              # what your agent loads every turn
python $S providers                          # which free models are reachable
python $S ask "Group into themes" --file reviews.txt
```

```text
$ python kanjoos.py outline server.log
log: 40,002 lines
levels: ERROR 900, WARN 269
distinct problems (first line, count, text):
  L22012   x186   ERROR [api] request 35791 failed: TimeoutError: acquiring a db connection took longer than 30000ms
  L22015   x713   ERROR [db.pool] could not connect to postgres: FATAL: sorry, too many clients already (pool=115/200)
  L40001   x1     ERROR [nightly-export] job failed after 3 retries: could not acquire db connection
changes (deploys, config, restarts, migrations):
  L21961   INFO  [config] reloaded by deploy 8f3c2a1 (DB_POOL_SIZE 20 -> 200, WORKERS 4 -> 8)   <- last change before the first problem
```

## Free models for grunt work

`kanjoos.py ask` tries these in order and falls back to the next one on errors or rate limits:

| Provider | Setup | Notes |
|---|---|---|
| **Ollama** (local) | `ollama pull qwen3:4b` | Private. The only option for client or personal data (`--local-only`). |
| **OpenRouter** `:free` models | `OPENROUTER_API_KEY` | $0 per token; 50 requests a day, or 1,000 once you've ever bought $10 of credits. kanjoos picks from the live free list. |
| **Gemini API** free tier | `GEMINI_API_KEY` | Rate-limited; free-tier prompts may be used by Google. |
| **Groq** free tier | `GROQ_API_KEY` | Rate-limited, very fast. |

Big inputs are split, processed part by part and merged (`--chunk-chars`, capped by `--max-chunks` so one call can't burn your daily quota). Pin a model with `KANJOOS_<PROVIDER>_MODEL`. Details: [references/free-models.md](skills/kanjoos/references/free-models.md).

## How Claude usage actually works

Paid Claude plans have a session limit that resets every five hours and a weekly limit, shared across claude.ai, Claude Code and Desktop. Usage is not counted in messages: it depends on how much text Claude processes. The main drivers are conversation length, attachments, tools such as web search and Research, the model, and the effort level. When you hit a limit you can wait for the reset, upgrade, or turn on usage credits, which are billed at API rates.

Because every turn re-sends the conversation, a one-line question late in a long chat costs far more than the same question in a fresh one. That's why kanjoos cares so much about what goes *into* context. More in [docs/how-claude-usage-works.md](docs/how-claude-usage-works.md).

## Limitations

- **It's instructions, not magic.** The model can ignore them, and they work best on capable models. Small models follow them less reliably.
- **Loading costs tokens.** The skill body is about 1,200 tokens. On a task that is already short and tight, it can cost more than it saves. The always-on adapters are about 230 tokens.
- **It can't switch your model** in most apps; it can only suggest a cheaper one.
- **Free models need network access.** Sandboxed chat apps (including claude.ai's code environment by default) usually can't reach them, so that part is skipped there.
- **Free tiers have tight request limits** and may log prompts. Keep private data on Ollama.
- **Token counts in the script are estimates** (about 4 characters per token for English), good for decisions, not billing.
- **The benchmark is small**: four tasks, one run each, one model, and costs are estimated from context size and tool calls rather than read from a bill. Treat the percentages as a direction, and send results from your own tasks.

## Contributing

Bug reports, benchmark results from other models and agents, and new adapters are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Edit `adapters/_source/` and run `python tools/build_adapters.py`; `pytest` must pass.

## License

MIT. Made by [Junaid Ahmed](https://github.com/creativeusthad) (Creative Usthad). If kanjoos saves you tokens, a ⭐ helps other people find it.
