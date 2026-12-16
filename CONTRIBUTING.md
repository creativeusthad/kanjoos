# Contributing to kanjoos

Thanks for helping make agents cheaper to run.

## Most wanted

- **Benchmarks from other models and agents** (Opus, Haiku, GPT, Gemini; Codex, Cursor, Gemini CLI). Run the cases in `evals/` and open a PR that adds your numbers to `benchmarks/RESULTS.md`.
- **Long-session measurements.** The current benchmark is three short tasks.
- **New adapters** for agents that don't read SKILL.md yet.
- **Better `outline` parsers** for more file types and log formats.

## Ground rules

1. Every word in `SKILL.md` costs tokens for every user, so it has to earn its place. `tests/test_skill_spec.py` caps the body at about 1,100 tokens and the description at about 130.
2. `scripts/kanjoos.py` stays standard-library only and Python 3.8+.
3. Edit `adapters/_source/`, then run `python tools/build_adapters.py`. Never edit the generated adapters by hand.
4. Never weaken the privacy rule: private data goes only to local models unless the user says otherwise.
5. Run `pytest` before you open a PR.
