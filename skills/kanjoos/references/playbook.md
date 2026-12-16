# kanjoos playbook by app

Read only the section for the app you are in.

## Claude apps (claude.ai, Desktop, mobile)

Usage is shared across Claude, Claude Code and Desktop, with a session window that resets every five hours and a weekly limit. What uses it up: message and attachment size, conversation length, tools such as web search and Research, model choice, effort level, artifacts, and multi-step work like running code or browsing.

Tips to pass on to the user (once, briefly, when relevant):

- Start a new chat for a new topic. Offer the handoff summary so nothing is lost.
- Put documents used again and again into a Project. Project content is cached and counts less when reused; the cache expires after a period of inactivity.
- Turn off connectors and tools (web search, Research) that this chat doesn't need.
- Pick a smaller model or lower effort, or turn off extended thinking, for simple tasks.
- Batch related questions into one message, and edit a message instead of sending a correction.
- Check Settings > Usage to see the session and weekly bars.

## Claude Code

- `/usage` shows plan bars and a breakdown of what used them, with suggested fixes. `/context` shows what is loaded right now.
- `/clear` between unrelated tasks; `/compact <what to keep>` to continue a long one. Compacting a huge context is itself a big request, so clear when you don't need continuity.
- `/model` and `/effort`: Sonnet or Haiku for routine work, Opus or high effort for hard problems. `MAX_THINKING_TOKENS` caps thinking on models with a fixed budget.
- Keep CLAUDE.md short (under about 200 lines). Move workflow instructions into skills, which load only when used.
- `/mcp`: disable servers you aren't using. Prefer CLIs (`gh`, `aws`, `gcloud`) to MCP servers.
- Subagents with `model: haiku` for searches, test runs and log reading.
- Hooks can trim noisy output before Claude sees it, for example keeping only the last 100 lines of test output.
- Idle sessions can still use tokens: scheduled `/loop` tasks, background check-ins and session recaps send the full context.

## Codex, Cursor, Gemini CLI, Copilot and other agents

- Keep AGENTS.md / GEMINI.md / rules files short; they load on every turn.
- Start a new session per task. Use the agent's compact or clear command when it has one.
- Choose the smaller or "mini" model for routine edits.
- Turn off MCP servers you don't need.
- The kanjoos core rules in `adapters/` are a 150-token always-on version for these files.

## Claude API (developers)

- Prompt caching: cache the long, stable prefix (system prompt, tools, documents). Cache reads cost a fraction of normal input.
- Message Batches API: about half price for work that can wait.
- Count tokens before sending with the token-counting endpoint, and set `max_tokens` to what you actually need.
- Route easy calls to Haiku and keep Opus for the hard ones.
- Trim tool results and retrieved documents before putting them in the prompt.
