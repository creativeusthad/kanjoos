# Free models for grunt work

`scripts/kanjoos.py ask` sends a task plus text to a free model and prints only the answer, so the big input never enters the main agent's context. It uses the standard library only and talks to every provider through the OpenAI-compatible chat API.

## Providers, in the order `--provider auto` tries them

| Provider | Setup | Cost and limits | Privacy |
|---|---|---|---|
| Ollama (local) | Install from ollama.com, then `ollama pull qwen3:4b` (or any model). Set `OLLAMA_HOST` if it isn't on `localhost:11434`. | Free, limited only by your machine. | Stays on your machine. The only option for private data. |
| OpenRouter `:free` models | `export OPENROUTER_API_KEY=...` (key from openrouter.ai). | $0 per token. 20 requests a minute; 50 a day, or 1,000 a day once the account has bought $10 of credits at some point. The free model list changes often, so kanjoos reads it live. | Some free providers log prompts. |
| Google Gemini API free tier | `export GEMINI_API_KEY=...` (key from Google AI Studio). | Free tier with rate limits set by Google. | Free-tier prompts may be used to improve Google products. |
| Groq free tier | `export GROQ_API_KEY=...` (key from console.groq.com). | Free tier with rate limits. Very fast. | See Groq's terms. |

If a provider fails or hits a rate limit, kanjoos moves on to the next one.

## Pin a model

Each provider picks a sensible model automatically. To choose one yourself:

```bash
export KANJOOS_OLLAMA_MODEL=qwen3:4b
export KANJOOS_OPENROUTER_MODEL=some-model:free
export KANJOOS_GEMINI_MODEL=gemini-flash-latest
export KANJOOS_GROQ_MODEL=llama-3.3-70b-versatile
```

Or pass `--provider` and `--model` on one call.

## Useful flags

- `--local-only`: refuse every remote provider. Use it for client or personal data.
- `--file A --file B`: several inputs; stdin also works.
- `--chunk-chars 24000`: inputs bigger than this are split, each part is processed, and the notes are merged in a final call (map-reduce). Lower it for small local models.
- `--max-chunks 12`: a ceiling on requests, so one call can't spend a whole day's free quota.
- `--dry-run`: show the plan (provider order, chunk count) without sending anything.

The stats line goes to stderr, so piping stdout gives only the answer.

## Good jobs for a free model

- Triage a 50,000-line log down to the distinct errors.
- Summarize a long transcript, PDF text or email thread into bullet points.
- Tag or classify hundreds of rows, reviews or tickets.
- Pull fields (names, dates, amounts) out of messy text.
- First-pass translation that the main model then polishes.

## Bad jobs for a free model

- Anything where a mistake is costly: final code, security, money, legal, medical.
- Tasks that need the conversation's context or judgment.
- Small inputs. If the text is under about 2,000 tokens, just read it; the round trip isn't worth it.
