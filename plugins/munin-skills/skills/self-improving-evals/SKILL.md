---
name: self-improving-evals
version: 2
description: Use when setting up evals for a new skill, adding binary assertions to an existing eval.json, running the autonomous Karpathy improvement loop overnight, or checking whether existing skill evals are binary and well-structured. Also use when asked about Layer 1 vs Layer 2 skill improvement, "never stop" loop prompts, or which quality criteria can and cannot be automated.
---

# Self-Improving Evals

Applies the Karpathy autonomous loop to skill output quality. Once set up, the loop can run overnight without human input: make one change to SKILL.md, retest, keep or revert, repeat until perfect score.

**This skill handles Layer 2 only.** Layer 1 (trigger reliability — does Claude invoke the skill at all?) is handled separately by the skill-creator's description improvement loop. Do not conflate them.

**Source:** Adapted from Simon Scrapes / Andrej Karpathy's auto-research pattern.

---

## Layer 1 vs Layer 2

| Layer | What it measures | Tool |
|-------|-----------------|------|
| **Layer 1** | Trigger reliability — does Claude invoke the skill when it should? | skill-creator description loop |
| **Layer 2** | Output quality — once triggered, is the output correct? | This skill (Karpathy binary assertion loop) |

Fix Layer 1 first (via skill-creator) before running the Layer 2 loop. A skill that never fires cannot be evaluated on output quality.

---

## Step 1: Read the SKILL.md

Read the target skill's SKILL.md in full. From it, extract:

- What the skill is supposed to produce (output format, required sections, required fields)
- Any explicit rules (forbidden patterns, word limits, structural requirements)
- What the output touches (files created, note properties written, folder placement)

Do NOT write assertions yet. First understand what the skill mandates.

---

## Step 2: Draft binary assertions

**The word "binary" is load-bearing.** Every assertion must resolve to true or false without human judgment. If two people could reasonably disagree on the result, it is not binary and must not be in the eval.

### Binary (automatable)

- Output file exists at the correct path
- File contains a specific heading (`## Key Points`)
- YAML property `source:` is present and non-empty
- Body does not contain em-dashes (`—`)
- Word count is under 500
- File is in the expected folder AND has a required property set (e.g. `AI-Processed: true`)
- Final paragraph does not end with a question mark
- A specific tag (`type/source/youtube`) is present
- A required callout block (`> [!abstract]`) is present
- A property value matches a pattern (ISO date, URL format)

### Not binary (requires human judgment — exclude from automated evals)

- "Key points are substantive, not just topic labels"
- "The summary preserves the speaker's voice"
- "Vault connections are genuinely relevant"
- "Atomic note suggestions are portable ideas, not containers"
- "The tone is appropriate"
- "The synthesis is insightful"

Write these criteria into SKILL.md as instructions, but do NOT put them in eval.json. They still matter — they just require periodic human review, not an automated loop.

---

## Step 3: Structure the eval.json

**Target: ~25 assertions across ~5 test prompts.** Group by structural concern — 5 assertions per group works well.

### eval.json format

```json
{
  "skill_name": "target-skill-name",
  "evals": [
    {
      "id": 1,
      "prompt": "A realistic user prompt that should trigger the skill",
      "expected_output": "Plain-language description of what correct output looks like",
      "assertions": [
        {
          "name": "descriptive_snake_case_name",
          "description": "One sentence: what is checked and why it matters",
          "type": "file_exists | content_match | behavior_check | not_contains | regex_match"
        }
      ]
    }
  ]
}
```

### Assertion types

| Type | Use for |
|------|---------|
| `file_exists` | Output file or folder exists at expected path |
| `content_match` | File contains a specific string or heading |
| `not_contains` | File does not contain a forbidden pattern |
| `regex_match` | Field matches a pattern (dates, URLs, tag format) |
| `behavior_check` | Observable side effect (file in correct folder, no extra files created) |

### Tips for good assertions

- Cover: file placement, required headings, required YAML fields, forbidden patterns, tag format, structural rules (callouts, bullet counts)
- Each test prompt should be meaningfully different (different input type, edge case, ambiguous trigger)
- Write one assertion per rule — don't bundle ("contains H2 and H3") into one check
- Name assertions in `snake_case` — used for logging and diff reading

---

## Step 4: Generate assertions from SKILL.md

If the skill already exists, Claude can draft the evals.json:

> "Read [skill]/SKILL.md. Draft an evals.json for it. Write ~25 binary assertions across 5 test prompts. Every assertion must be objectively true/false — no subjective quality judgments. Group by structural concern (file placement, required fields, required headings, forbidden patterns, structural rules). Show me the draft before saving."

Review the draft. Flag any subjective assertions and replace them with binary equivalents or move them out of the file entirely.

---

## Step 5: Write the loop prompt

The autonomous loop prompt has three required components. Without all three, it breaks:

1. **What to improve:** point at the SKILL.md file
2. **How to score:** point at the evals.json, run each test, count pass rate
3. **Never stop:** explicit instruction not to pause for human confirmation

### Template

```
Run a self-improvement loop on [skill-name] at [skills-folder]/[skill-name]/SKILL.md.

Use the eval file at [skills-folder]/[skill-name]/evals/evals.json to score each iteration.
[Include any input artifacts needed for testing, e.g. "Use [URL] as test input."]

Check all assertions. If any fail, make one targeted change to SKILL.md that addresses the root cause of the failures. Re-run. If the score improves, keep the change. If it drops, revert it and try a different change.

Keep looping until you reach a perfect score or are manually interrupted. Do not pause to ask for confirmation. The human may be asleep. Log each iteration: score, what changed, keep or revert.
```

**Critical:** "Do not pause to ask for confirmation" is what makes overnight runs work. Without it, the loop stalls waiting for approval after each iteration.

---

## Step 6: Run the loop

Paste the loop prompt into Claude Code. The loop will:

1. Run all test prompts from evals.json
2. Score each assertion (pass/fail)
3. If score is perfect: stop
4. If not: make one change to SKILL.md targeting the root cause of failures
5. Retest, keep or revert, repeat

**One change per iteration** — this makes it easy to see what helped and what didn't. Bundling multiple changes loses the signal.

---

## After the loop

When the loop finishes (perfect score or manually stopped):

- Review the SKILL.md changes. The loop only optimizes for binary assertions — manually check the non-binary criteria that were excluded from evals.
- If the loop made changes that feel off, roll back individual ones via git diff.
- Add the final evals.json path to your skill index, if you keep one.
- Run the skill-creator description loop (Layer 1) if trigger reliability is also a concern.

---

## Rules

- **Binary only.** If an assertion requires judgment, it does not belong in evals.json.
- **~25 assertions across ~5 prompts.** Under-specifying (~5 assertions) leaves too many gaps; over-specifying (~100) slows every loop iteration.
- **One change per iteration.** Bundling changes loses the diagnostic signal.
- **Never stop instruction is mandatory.** Without it, the loop is not autonomous.
- **Layer 2 only.** Do not put trigger-reliability tests in the binary eval loop. Use skill-creator for that.
