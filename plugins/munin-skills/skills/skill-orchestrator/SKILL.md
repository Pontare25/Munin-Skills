---
name: skill-orchestrator
version: 2
description: Use when decomposing a compound task into independent parallel sub-tasks, dispatching multiple agents each requiring a different skill, applying explicit success gates before accepting agent outputs, or running N agents on the same problem and keeping the one that passes (Ralph Wiggum pattern). Triggered by batch process, dispatch agents, orchestrate, run in parallel, independent tasks.
---

# Skill Orchestrator

Two patterns. Pick one before dispatching anything.

## Pattern A — Fan-out (different tasks in parallel)

Multiple independent tasks, each handled by its own agent with its own skill loaded. Use when tasks are semantically different: batch YouTube processing, parallel vault searches, simultaneous document generation.

## Pattern B — Ralph Wiggum (same task, N agents, keep the winner)

N agents run the same prompt on the same problem with fresh context windows. Progress lives in files and git history, not model memory. Whichever agent's output passes the backpressure gates wins. The rest are discarded. Use when a task is difficult, non-deterministic, or high-stakes enough that you want multiple independent attempts filtered by outcome quality.

The loop looks dumb until you see what it does.

---

## Step 1: Decompose and classify

For each task, answer:
- Is it independent? (Can it run without waiting for another task's output?)
- Is it deterministic? (Will one well-prompted agent reliably produce acceptable output, or do you need multiple attempts?)

Independent + deterministic → Pattern A (fan-out)
Independent + non-deterministic or high-stakes → Pattern B (Ralph Wiggum)
Dependent → resolve the dependency first, then orchestrate the rest

For each task, name the skill it requires. If a task needs a skill you haven't read, read it now.

---

## Step 2: Define gates before dispatching anything

A gate is a binary pass/fail check. Write it before you write the agent prompt.

Good gates (binary, automatable):
- File exists at `_Raw/Videos/YT - <title>.md`
- File contains `## Key Points`
- Frontmatter has `source:`, `author:`, `AI-Processed: true`
- File does not contain em-dashes
- Search returned N distinct vault paths that all resolve to real files
- No file was edited that wasn't in scope

Bad gates (require judgment — use as instructions to the agent, not as gates):
- "Summary is substantive"
- "Connections are relevant"
- "Tone is appropriate"

Write gates as a list per task before Step 3. If you cannot write a binary gate for a task, it is not ready to orchestrate — clarify requirements first.

**Obsidian vault gate patterns:**

```
GATE: note_exists
  Check: obsidian read path="<expected-path>" → no error
  Fail: agent did not create the file

GATE: has_required_sections
  Check: file contains "## Key Points" AND "## Summary"
  Fail: agent wrote a partial note

GATE: correct_folder
  Check: file path starts with expected prefix
  Fail: agent used wrong destination

GATE: no_em_dashes
  Check: file does not contain " — "
  Fail: agent violated style rule

GATE: frontmatter_complete
  Check: YAML contains source:, created-date:, AI-Processed: true
  Fail: agent skipped frontmatter
```

---

## Step 3: Write the agent prompt contract

Each subagent gets a self-contained prompt. Subagents have no session context.

**Required sections in every agent prompt:**
1. **Vault root** — exact path
2. **Skills to load** — list the skill paths to read before starting (not embedded unless content is short)
3. **Task** — exactly what to do
4. **Output contract** — the structured return value you will check against gates
5. **Rules** — no git commits, obsidian CLI for vault reads/writes, no edits outside scope

**Output contract format:**

```
Return a JSON block at the end of your response:
{
  "status": "success" | "partial" | "failed",
  "outputs": [
    { "path": "<vault-relative path>", "description": "<one line>" }
  ],
  "errors": ["<any error or skip reason>"]
}
```

This is what you gate against. If `status` is not `success`, the agent failed the gate.

---

## Step 4: Dispatch in a single message

All agents in one message = they run concurrently. Agents in separate messages run sequentially. This is the entire point.

**Pattern A dispatch (fan-out):**

```
[Agent 1 tool call: Task A with its prompt]
[Agent 2 tool call: Task B with its prompt]
[Agent 3 tool call: Task C with its prompt]
```

**Pattern B dispatch (Ralph Wiggum):**

Set N = 3 for typical tasks, N = 5–8 for high-stakes or consistently failing tasks.

```
[Agent 1 tool call: same prompt + "save output to worktree-1/"]
[Agent 2 tool call: same prompt + "save output to worktree-2/"]
[Agent 3 tool call: same prompt + "save output to worktree-3/"]
```

Each Ralph Wiggum agent saves its output to an isolated location. You pick the winner after applying gates.

---

## Step 5: Apply gates, handle failures

When all agents return:

1. Apply every gate against each agent's output contract and actual output.
2. An agent **passes** if ALL its gates pass.
3. An agent **fails** if ANY gate fails.

**Pattern A failure handling:**
- Log the failure with the specific gate that failed
- Re-dispatch that agent only (not the whole fleet) with the gate failure as explicit context in the new prompt: "Your previous attempt failed because: [gate]. Retry."
- Max 2 re-dispatches per task before escalating to the user.

**Pattern B failure handling:**
- Discard all failing agents
- If 1+ agents passed: use the first passing output (or best output if multiple pass)
- If 0 agents passed: either re-run the whole fleet or escalate with the specific gate failure as context for prompt revision

Report to the user: how many agents passed, which gate(s) caught failures, and which output was accepted.

---

## Rules

- **Gates are written before dispatch.** Never accept output, then retrospectively define what would have been acceptable.
- **Single message dispatch.** Two tool calls in two messages is not parallel orchestration, it is sequential.
- **Subagents have no session context.** Every skill reference in an agent prompt must be a path the agent can read itself. Do not assume it knows what you know.
- **Output contracts are required.** A prompt without a structured return format produces an answer you cannot gate against.
- **Pattern B agents need isolated output locations.** Shared write locations cause conflicts. Use distinct paths.
- **No git operations.** Agents must not run git add, commit, or push. The orchestrating session (or the user) handles commits.
- **Vault CLI for vault files.** obsidian create/read/append for `.md` files. Exception: Templater files and large content.

---

## Obsidian vault orchestration examples

### Example 1: Batch YouTube processing (Pattern A)

Three independent videos, three agents, fan-out:

```
Task decomposition:
- Agent A: process video 1 (skill: a video-summarizer skill)
- Agent B: process video 2 (skill: a video-summarizer skill)
- Agent C: process video 3 (skill: a video-summarizer skill)

Gates per agent:
- note_exists: Sources/Videos/YT - <title>.md
- has_required_sections: ## Key Points, ## Summary
- frontmatter_complete: source, author, AI-Processed: true
- no_em_dashes

Dispatch: single message, 3 Agent tool calls
```

### Example 2: Vault migration (Pattern B)

Migrating a difficult note where format is ambiguous, try 3 agents:

```
Task: Normalize this note to the vault's current standard (correct properties, tags, maturity)
N = 3 agents, each saves to Migration/staging-N/<note>.md

Gates:
- file_exists at staging path
- frontmatter has: maturity, tags matching on/* pattern, created-date
- no_em_dashes
- has_required_sections: one H1, one H2 minimum

Keep first passing agent. Discard others.
```

---

## Choosing N for Ralph Wiggum

| Task type | Recommended N |
|-----------|---------------|
| Straightforward but high-stakes | 3 |
| Consistently failing in single-agent runs | 5 |
| Extremely complex or novel | 8 |
| Simple with clear success criteria | 2 |

Diminishing returns past N=8. If the task is failing at N=8, the problem is the prompt or the gates, not the fleet size.
