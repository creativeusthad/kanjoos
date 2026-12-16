# kanjoos benchmark

## Round 2 (latest): what it costs and what it saves

Run on 2026-12-16 with Claude Sonnet 5.5 as the agent, skill v1.0.1, four tasks, one run each with and without the skill. Replies, grades and timings are in [`runs-round-2/`](runs-round-2).

| Task | Words in reply, without → with | Tool calls | Est. cost at Sonnet API rates, without → with | Checks |
|---|---|---|---|---|
| Explain git merge vs rebase | 453 → 172 (−62%) | 1 → 2 | $0.041 → $0.048 (+17%) | 3/4 → 4/4 |
| Fix a double-discount bug | 67 → 62 (−7%) | 5 → 5 | $0.082 → $0.088 (+7%) | 3/3 → 3/3 |
| Find the cause in a 3 MB log | 475 → 323 (−32%) | 7 → 5 | $0.151 → $0.097 (**−36%**) | 3/3 → 3/3 |
| Answer from a 59 KB handbook | 198 → 202 (+2%) | 3 → 4 | $0.063 → $0.077 (+22%) | 4/4 → 4/4 |
| **All four** | **1,193 → 759 (−36%)** | 16 → 16 | **$0.337 → $0.309 (−8%)** | **13/14 → 14/14** |

Also: 22% less new material left in the context (23.0k → 18.0k tokens), and 30% less time (75 s → 53 s).

### How the cost is estimated

The test agents report the final context size and the number of tool calls, not a per-type token bill, so cost is estimated with Claude Sonnet 5.5 list prices (input $2, 5-minute cache write $2.50, cache read $0.10, output $10 per million tokens; usage credits on paid plans are billed at these API rates):

- every model call re-reads the base context (about 114k tokens in this test harness) plus what the task has added so far, at the cache-read price;
- new material in the context is written to the cache once;
- output is the reply (written to a file and then sent) plus about 60 tokens per tool call.

On Opus 5.5 every figure doubles: $0.674 → $0.619 for the four tasks. With a leaner base context of about 25k tokens, typical of a plain Claude Code session, the same runs come out at $0.159 → $0.131 (−17%).

### What this says

- **The saving is real but modest on one-off tasks: about 3 US cents on Sonnet (6 on Opus) across these four.** It's largest when there's a lot to read (the log: −36%).
- **On quick questions it can cost a little more**, because loading the skill is one extra step and every step re-reads the whole context. The shorter answer doesn't always pay that back within a single question.
- **It should pay off over a longer session** (not measured yet): the skill loads once, then every later answer is shorter and every later step carries less material.
- **Sonnet is already lean** when it reads files: without the skill it grepped the handbook and the log instead of reading them whole. Agents that read whole files by habit should save more.

## Round 1: the first draft and what we changed

Run on 2026-12-16 with Claude Sonnet as the agent, one run per task and configuration. Prompts, input files and graders are in [`../evals`](../evals); every reply and grade is in [`runs/`](runs).

### Results (skill v1.0 vs no skill, three tasks)

| Task | Words in reply, without | Words in reply, with | Change | Checks passed, without | Checks passed, with |
|---|---|---|---|---|---|
| Explain git merge vs rebase | 385 | 189 | −51% | 3/4 (too long) | 4/4 |
| Find the root cause in a 3 MB, 40,000-line log | 455 | 305 | −33% | 3/3 | 3/3 |
| Fix a double-discount bug so the tests pass | 100 | 70 | −30% | 3/3 | 3/3 |
| **Total** | **940** | **564** | **−40%** | **9/10** | **10/10** |

Output is the most expensive kind of token (about 5x input on Claude's API pricing), and every later turn re-sends these replies as input, so a 40% shorter reply keeps saving for the rest of the session.

Tool calls: the log task took 5 calls with the skill and 4 without; the bug fix took 6 and 2 (the extra calls include reading the skill itself and running the tests).

### Where it didn't help, and what we changed

- **Total tokens per run went up about 1–3%** (109.1k vs 107.2k on average). Each run carries roughly 100k tokens of agent system prompt, and with the skill the agent also reads SKILL.md (about 1.2k tokens). In a three-turn task that overhead isn't paid back; in a long session the shorter replies and smaller reads are re-sent on every turn, so the balance improves the longer you work. We haven't measured long sessions yet.
- **Version 0.1 added steps.** On the log task the first draft made the agent run `peek` and `outline` before grepping: 8 tool calls against the baseline's 4. v1.0 says to grep directly when you know the pattern and to batch commands, because each tool call re-sends the context.
- **Version 0.2 read too little and missed the cause.** It found the "too many clients" errors but not the deploy that raised `DB_POOL_SIZE` from 20 to 200, so it scored 2/3 ([reply](runs/find-root-cause-in-big-log/iteration-2-regression/reply.md)). v1.0 fixes this in two places: `outline` now lists deploy, config, restart and migration lines and marks the last change before the first error, and SKILL.md says that reading less must not mean missing evidence.
- **Sonnet is already fairly lean.** Without the skill it grepped the big log instead of reading it, and it showed a focused fix instead of the whole file. The gains come from shorter answers more than from avoided reads. Agents that read whole files by habit should gain more.

## Script savings (no model involved)

| Input | Raw size | kanjoos output |
|---|---|---|
| `server.log`, 40,002 lines, 3.0 MB | ~750,000 tokens | `outline`: ~250 tokens with the 3 distinct errors and the deploy that caused them |
| `kanjoos.py`, 31 KB | ~8,000 tokens | `outline`: ~600 tokens of function names with line numbers |

## Cost of the skill itself

| Part | When it's in context | Approx. tokens |
|---|---|---|
| Name and description | Every turn, in the skill list | ~110 |
| SKILL.md body | From the turn it's used | ~1,200 |
| references/*.md | Only if the agent opens one | ~750 each |
| Always-on adapter (AGENTS.md etc.) | Every turn, if you install it | ~230 |

Token figures from kanjoos are estimates (about 4 characters per token for English).

## Reproduce

With Claude Code v2.1.269 or later, from the repo root:

```bash
claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

These are real model runs and use your plan or API credits. Results from other models and agents are very welcome as a pull request.
