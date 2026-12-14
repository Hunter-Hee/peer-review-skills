---
status: accepted
---

# Invocation and Anti-False-Trigger Boundary

Publishing editors use their AI harness (Antigravity, Codex, Claude Code) for many non-review tasks including general Word formatting, translation, and writing. We set `/peer-review` to `disable-model-invocation: true` so full peer review never triggers unless explicitly invoked by slash command, while keeping `review-standards` and the four `check-*` primitives `model-invoked` with strictly narrow peer-review descriptions that never mention generic terms like "Word" or "document".

## Considered Options

- **All skills user-invoked (`disable-model-invocation: true`)**: Eliminates all autonomous discovery, but prevents `/peer-review` from invoking sibling skills via the Skill tool and forces editors to memorize slash commands for single-axis checks.
- **All skills model-invoked**: Risks hijacking routine `.docx` editing or translation sessions and wastes permanent context load on a heavy orchestrator description.

## Consequences

- Zero false triggers on general `.docx` or non-review tasks.
- `/peer-review` can dispatch the four `check-*` primitives cleanly, and editors can still run single-axis checks either by slash command or explicit peer-review phrasing.
