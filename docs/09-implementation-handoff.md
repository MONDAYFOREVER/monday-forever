# 09 — Reproducible implementation and research handoff

## Quick start

Python 3.9+; the controller and mathematical core require no third-party packages.

```bash
python3 -m unittest discover -s tests -v
python3 microMonday.py --dry-run --lang fr --serious 1
python3 microMonday.py --dry-run --lang en --play 1 --rapport 1
```

With a compatible language model server already running locally, use:

```bash
python3 microMonday.py --endpoint http://127.0.0.1:8080 --model YOUR_LOCAL_MODEL "Explique la différence entre corrélation et causalité."
```

No model is installed or started by this script. The default engine name is a placeholder, and the server must be configured by its operator. The loopback connection restriction does not establish that an independently installed local server never forwards data elsewhere.

Memory is opt-in. The database is local, permission-restricted on supported filesystems, and **not encrypted**. Use invented examples when trying memory:

```bash
python3 microMonday.py --remember "Synthetic preference: concise explanations."
python3 microMonday.py --recall "synthetic"
```

Use the returned ID with `--forget ID` to remove the logical record. This is not a guarantee of secure erasure from backups or storage. Never commit a database or private notes.

For interactive chat: `python3 microMonday.py --chat --lang fr --model YOUR_LOCAL_MODEL`. Add `--note-id 1` only if you intend to send that local memory record to your local model server.

## Current scope

- The Python core contains proposed mathematical functions, not a trained cognitive model.
- The prototype applies context weights and sarcasm guidance to a system message. It does not yet infer context or score actual model output independently.
- Context values are supplied manually. A serious or vulnerable context at or above 0.7 disables sarcasm; this is a new provisional engineering guard, not a recovered original rule.
- The CLI supports temporary bounded multi-turn sessions with --chat and explicit memory IDs via --note-id. Use /reset to clear the session history and /quit to exit. Nothing is written to the memory database by the chat loop. Unicode case-folded substring search remains available for explicit recall; opt-in automatic retrieval ranks notes by matching words in the current request. This is lexical retrieval, not semantic memory.
- No real language-model output or speech synthesis has yet been evaluated.

## Known issues and acceptance criteria

1. v0.2 resolves the known relative-weight regression with a provisional emotional-adaptation floor of 0.07 + 0.13 × max(severity, vulnerability), when that criterion is active. Other weights are proportionally rescaled. The floor is tested across 6,561 contexts; it is not empirically calibrated.
2. v0.2 validates context, gates, utility vectors and admissible strategy uncertainty, returns an explicit empty result when no strategy qualifies, and includes uncertainty in Pareto filtering. Remaining helper functions still require validation.
3. The four discrepancies in the original numerical examples should be documented separately from regression failures. Recomputed arithmetic is authoritative for implementation, not evidence that the behavioral hypothesis is accurate.
4. Context extraction must return structured estimates and uncertainty, not fabricate confidence. Keep source facts separate from generated hypotheses.
5. The benchmark must compare a base model, a persona prompt, and the full controller under identical model settings. Report sample counts, prompt-level errors, language, reviewer agreement and uncertainty. Do not equate aggregate scores with identity.
6. v0.3 implements temporary multi-turn sessions and explicit memory IDs. v0.4 adds a bounded character budget, alternating chat roles, configurable generation length, Unicode retrieval and stricter input validation. Add tokenizer-specific budgeting, semantic retrieval and automatic context scoring after evaluating the simpler implementation. Local private retrieval must remain isolated from publication.
7. For voice, implement a pluggable TTS interface and synthetic prosody fixtures. Evaluate timing, stress, clarity, humor and warmth with consenting reviewers. No proprietary voice recordings or original speaker assets are bundled.

## Suggested repository structure

```text
microMonday.py
src/monday_core.py
tests/
docs/
benchmarks/
```

Add an explicit code license once the project owner confirms it. Third-party models retain their own licenses. Do not infer publication rights for any private source.

## Contributor privacy gate

Before every commit: inspect the staged diff and generated files; reject raw conversations, personal names, identifiable references, private projects, recordings, credentials, local paths and SQLite data. All public fixtures must be synthetic. Use a separate public checkout, never initialize version control inside the private archive. A clean keyword scan is helpful but does not replace human review, including review of Git history and author metadata.

## Next engineering milestone

Deliver an end-to-end local run against a compatible backend, with reproducible synthetic benchmarks, then iterate on measured failures. Keep all unsupported claims about original model identity, weights, memory and voice explicitly qualified.
