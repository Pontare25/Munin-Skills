---
name: obsidian-templater
version: 6
description: Use when creating or editing Templater templates for Obsidian -- files that use <% %> tags, tp.date, tp.file, tp.system, tp.frontmatter, or other tp.* functions. Also use when the user mentions Templater, template variables, or dynamic note creation in Obsidian.
---

# Obsidian Templater Skill

Templater is an Obsidian plugin for inserting dynamic content into notes via `<% %>` tags. Templater templates live in the template folder configured in Templater's settings (check the target vault). Other template types (Web Clipper templates, snippets) do not use Templater syntax — this skill only covers Templater templates.

---

## Vault Conventions

Before creating or editing a template, check the target vault's own conventions:

- **A boilerplate or base template**, if one exists, defines the frontmatter fields every template must include and their order. Match it exactly; leave fields empty rather than omitting them.
- **Property key casing**: most vaults standardize on lowercase keys (e.g. `created-date:` not `Created-date:`).
- **Folder conventions**: match the frontmatter to the folder the note will live in (e.g. knowledge notes carry `up`/`related` wikilinks, calendar notes carry a `date`, project notes carry a `status` with a suggester).
- **When the boilerplate changes**, all existing templates in the vault must be updated to match — add new fields, remove deleted ones, rename renamed ones.

---

## Template patterns

Reference patterns for common note types. Adapt frontmatter fields to the target vault's conventions.

### Daily note pattern
```
---
date: <% tp.date.now("YYYY-MM-DD") %>
day: <% tp.date.now("dddd") %>
week: <% tp.date.now("W") %>
created-date: <% tp.date.now("YYYY-MM-DD") %>
---
# <% tp.date.now("dddd, MMMM Do YYYY") %>

## Tasks

- [ ] 
<% tp.file.cursor() %>
```

### Meeting note pattern
```
<%*
const attendees = await tp.system.prompt("Attendees (comma-separated)")
-%>
---
date: <% tp.date.now("YYYY-MM-DD") %>
attendees: <% attendees %>
up:
related:
created-date: <% tp.date.now("YYYY-MM-DD") %>
tags:
  - meeting
---

# Meeting — <% tp.date.now("YYYY-MM-DD") %>

**Attendees:** <% attendees %>

## Agenda

## Notes

## Action Items

- [ ] 
<% tp.file.cursor() %>
```

### Project note pattern
```
<%*
const title = await tp.system.prompt("Project name", tp.file.title)
const status = await tp.system.suggester(
  ["On", "Ongoing", "Simmering", "Sleeping", "Done"],
  ["1-on", "2-ongoing", "3-simmering", "4-sleeping", "5-done"]
)
await tp.file.rename(title)
-%>
---
title: <% title %>
status: <% status %>
up:
related:
collections:
created-date: <% tp.date.now() %>
---
# <% title %>

## Goal

## Context

## Next actions

- [ ] 
<% tp.file.cursor() %>
```

---

## Triggering Templates

### In the Obsidian UI

Two methods — both produce the same result; they differ in which comes first: naming the note or picking the template.

**Method A — Insert into existing note (standard for meeting and calendar notes):**
1. Create a new note (Ctrl+N) and give it the intended title (e.g. "AI-Skills meeting")
2. With that note active, open Command Palette → "Templater: Open insert template modal"
3. Select the template

`tp.file.title` returns the title from step 1. If the template calls `tp.file.move`, it moves the note based on that title. The initial filename you chose determines the final filename.

**Method B — Create new note from template:**
1. Open Command Palette → "Templater: Create new note from template"
2. Select the template; provide a filename when prompted (or the template handles naming via `tp.file.rename`)

`tp.file.title` at execution time is whatever Obsidian assigned before the template ran. Templates that call `tp.file.rename` or `tp.file.move` replace this.

### Via CLI (from Claude Code)

CLI equivalent of Method B. Creates a note and immediately applies the template in one command.

```powershell
obsidian templater:create-from-template template="Templates/Meeting Template.md" file="meeting-title.md" open
```

| Parameter | Notes |
|-----------|-------|
| `template` | Path relative to vault root, e.g. `Templates/Project Template.md` |
| `file` | Initial output path. If the template calls `tp.file.move()`, Templater relocates the note automatically — the command returns the final path. |
| `open` | Opens the created file in Obsidian after creation (optional) |

**Windows — PowerShell tool only.** Fails with exit code 127 from the Bash tool. Always use the PowerShell tool.

**No spaces in `file=` on Windows.** PowerShell 5.1 splits on spaces, so `file="test meeting.md"` becomes two separate args. Use hyphens or underscores: `file="test-meeting.md"`.

**Interactive prompts are not bypassed.** If the template calls `tp.system.prompt()` or `tp.system.suggester()`, a modal opens in Obsidian. Obsidian must be open; the user confirms in the app window. The command waits and returns the final file path once the template completes.

**Not the same as `obsidian create ... template=`.** The `create` command uses Obsidian's built-in template system — it copies the file verbatim without evaluating `<% %>` expressions. Only use `templater:create-from-template` for Templater templates.

**After creation.** Set text properties with `obsidian property:set` via PowerShell. Set wikilink properties (e.g. `up:`) with the Edit tool directly on the file — the CLI does not handle `[[wikilink]]` values reliably.

### Debugging template errors

"Template parsing error, aborting." is Templater's catch-all — the real error is in the console.

1. Run `obsidian dev:debug on` to start capturing console output
2. Trigger the template in Obsidian
3. Run `obsidian dev:console` to see the actual error

To inspect a template's content without running it: use the Read tool or `obsidian read path="..."`. Never use `obsidian eval` to call Templater's internal parse/render APIs — they execute the full template including side effects (see Gotchas).

---

## Templater Essentials

### Command types
| Tag | Use for |
|-----|---------|
| `<% expr %>` | Insert a value |
| `<%* code %>` | Run JavaScript (no output) |
| `<%~ expr %>` | Dynamic -- re-evaluates on every note open |

### Whitespace control
Use `-%>` on control-flow lines to suppress blank lines:
```
<%* if (condition) { -%>
Content
<%* } -%>
```

### Key functions
```
tp.date.now(format?, offset?)         // format: moment.js tokens, offset: days or "P-1M"
tp.date.now("dddd, MMMM Do YYYY")    // → "Friday, May 8th 2026"
tp.file.title                         // note title without extension
tp.file.rename(newTitle)              // rename the file
tp.file.cursor()                      // place cursor here after insertion
tp.file.include("[[Note]]")           // embed another note/template inline
tp.system.prompt("Label", default?)   // text input modal
tp.system.suggester(labels, values)   // dropdown picker
tp.system.clipboard()                 // paste from clipboard
tp.frontmatter.fieldName              // read a frontmatter value (read-only)
```

---

## Template Composition

Keep reusable blocks (e.g. shared dataview query sections) as plain markdown sub-template files (no frontmatter, no top-level headings) in a dedicated sub-templates folder. Include them in any template using `tp.file.find_tfile`:

```
<% await tp.file.include(tp.file.find_tfile("Meetings query sub-template")) %>
<% await tp.file.include(tp.file.find_tfile("Task log sub-template")) %>
```

**Rules:**
- Never duplicate query blocks inline — always use `tp.file.include`
- Use `find_tfile("filename")` not a wikilink string — more reliable when filenames are unique; folder path doesn't matter
- Included content is baked in at note-creation time — existing notes are unaffected by later changes to the sub-template
- Sub-template files have no frontmatter and no top-level `##` headings — headings are controlled by the parent template or callout

---

## Gotchas

| Mistake | Fix |
|---------|-----|
| Forgetting `await` | All `tp.system.*` and `tp.web.*` calls are async -- always `await` |
| Using `tp.file.title` after rename | Rename first, then use your variable -- `tp.file.title` won't update |
| Writing frontmatter via `tp.frontmatter` | It's read-only -- set values in the YAML block using variables |
| Extra blank lines in output | Add `-%>` to closing tags on control-flow lines |
| Passing argument names in calls | Only values: `tp.date.now("YYYY-MM-DD")` not `tp.date.now(format: "YYYY-MM-DD")` |
| Using `obsidian create ... template=` for Templater templates | That command uses Obsidian's built-in template system, not Templater — `<% %>` expressions are NOT evaluated. Use `obsidian templater:create-from-template` instead. |
| Calling `templater:create-from-template` from the Bash tool on Windows | Returns exit code 127. Use the PowerShell tool instead. |
| Calling `templater.read_and_parse_template()` or `parse_template()` via `obsidian eval` for diagnostics | These are live execution functions — they run the full template including side effects like `tp.file.move`, which can permanently move files. Never call them for inspection. Use the Read tool or `obsidian read` to inspect template content. |
| Spaces in `file=` value on Windows | PowerShell 5.1 splits on spaces, so `file="test meeting.md"` becomes `file=test` and `meeting.md` as separate args. Use hyphens or underscores: `file="test-meeting.md"`. |
