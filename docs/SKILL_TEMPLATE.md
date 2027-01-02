# Skill template
The user's format for every new skill or sheet. Copy the block, fill it, delete what does not apply.

- **No fluff:** no introductions, philosophy, disclaimers or generic advice.
- **Length:** about 300 words or 40 lines. Use fragments where clear. Delete any line that does not change how the skill is carried out.
- **Grounded:** only behavior, commands, inputs and outputs that were given, tested or linked. Write `[TBD]` for what is missing.
- **Imperative:** "Run X", "Output Y".

```markdown
---
name: skill-name
description: One sentence: what it does and when to use it.
---

# Name
One sentence: what it does and when to trigger it. One line: when not to.

## Inputs
- Required inputs

## Steps
1. Direct command (5 to 7 steps at most)

## Output
What it returns.

## Constraints
- Up to 3 hard rules or known failures
```

Link the new file from its `SKILL.md`, from the role that uses it, and from `docs/INDEX.md`. `tests/test_skeletal_rigging.py` shows how to test format and links.
