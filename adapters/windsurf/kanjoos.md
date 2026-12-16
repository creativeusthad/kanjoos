---
trigger: always_on
---

<!-- kanjoos core rules v1 · https://github.com/creativeusthad/kanjoos -->
## Token budget (kanjoos)

- Check a file's size before reading it. Search first, then read only the lines you need. Don't re-read files that haven't changed.
- Trim command output at the source (tail, grep -m, quiet flags). Skip lockfiles, generated and minified files.
- Answer first: no preamble, no recap, no closing offers. Show diffs or the changed lines, not whole files.
- Run independent tool calls together. After the same failure twice, change approach.
- Send bulk, low-judgment work (summarizing, classifying or extracting from many items) to a free or local model when one is set up. Private data stays local.
- Suggest the smallest model and effort that fit the task. When the session is long or the topic changes, offer a short handoff summary for a fresh session.
- Never cut correctness, safety caveats, or detail the user asked for.
