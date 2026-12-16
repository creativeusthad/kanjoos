# How Claude usage works (and where tokens go)

A plain-language guide, checked against Anthropic's help center in December 2026. Plans and limits change, so follow the links for the current details.

## The two limits on paid plans

- **Session limit**: resets five hours after your first message in that window.
- **Weekly limit**: resets once a week at a fixed time assigned to your account. Some plans also have a separate weekly limit for the top model tier.

Claude, Claude Code and Claude Desktop all draw from the same allowance. You can see both bars in **Settings > Usage**. Usage isn't counted in messages; it depends on how much work Claude does.

Sources: [How do usage and length limits work?](https://support.claude.com/en/articles/11647753), [Usage limit best practices](https://support.claude.com/en/articles/9797557).

## What uses it up

Anthropic lists these factors: message length, attachment size, how long the conversation already is, tools such as web search and Research, the model, the effort level, artifacts, and multi-step work like running code, creating files or browsing.

The one people miss: **each new message re-sends the whole conversation**. A question late in a long chat carries everything above it, including files and tool results. In Claude Code the same is true of every tool call. That's why starting fresh is one of the best savings.

## What happens when you hit a limit

You can wait for the reset, upgrade, or turn on **usage credits**. With credits on, requests past your limit switch to pay-as-you-go at standard API rates instead of stopping. You prepay, can set a monthly spending cap, and can buy discounted usage bundles. Credits bought on or after December 7, 2026 generally expire 12 months after purchase.

Source: [Manage usage credits for paid Claude plans](https://support.claude.com/en/articles/12429409).

## The habits that save the most

1. **New topic, new chat.** Carry over a short summary instead of the whole history (kanjoos's "handoff").
2. **Put reused documents in a Project.** Project content is cached and counts less when reused. The cache expires after a period of inactivity.
3. **Match the model and effort to the job.** Smaller models and lower effort use less. Turn extended thinking off when you don't need it.
4. **Turn off tools you don't need** in that chat: web search, Research, connectors.
5. **Batch questions and edit instead of correcting.** One clear message beats three follow-ups.

## Claude Code

- `/usage` shows your plan bars plus a breakdown of what used them (skills, subagents, MCP servers) with suggested fixes. `/context` shows what's loaded right now.
- `/clear` between unrelated tasks. `/compact <what to keep>` to continue a long one. Compacting a huge context is itself a big request.
- `/model` and `/effort` to match the job. Subagents can run on Haiku.
- Keep CLAUDE.md short (Anthropic suggests under about 200 lines) and move workflow instructions into skills, which load only when used.
- Disable MCP servers you don't use (`/mcp`), and prefer CLIs such as `gh`.
- Idle sessions can still use tokens: scheduled loops, background check-ins and session recaps re-send the context.

Source: [Manage costs effectively](https://code.claude.com/docs/en/costs).

## API developers

Prompt caching makes repeated prefixes much cheaper to re-read, the Message Batches API is cheaper for work that can wait, and the token-counting endpoint lets you measure before you send. See the [pricing page](https://claude.com/pricing#api).
