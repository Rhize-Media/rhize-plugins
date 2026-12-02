---
description: Write, share or record a decision memo, or memo a finished Slack huddle — forwards to the decision-memo skill
argument-hint: "[write|share|record|huddle] [what to memo]"
---

# /rhize-ops:memo

Short alias for the `rhize-ops:decision-memo` skill. It holds no procedure of its own.

Invoke the `rhize-ops:decision-memo` skill and pass `$ARGUMENTS` through unchanged. When the first
word is `write`, `share`, `record` or `huddle`, the skill runs that part directly. With no
argument, the skill works out which part the conversation calls for.

- `/rhize-ops:memo` followed by a brain dump writes a memo.
- `/rhize-ops:memo share` shares the current memo as the pre-read.
- `/rhize-ops:memo record` records the outcome on a memo.
- `/rhize-ops:memo huddle` finds the latest Slack huddle notes from a configured source and
  offers its decisions as memos.

The skill is also invocable directly as `/rhize-ops:decision-memo`.
