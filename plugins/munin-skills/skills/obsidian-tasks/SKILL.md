---
name: obsidian-tasks
version: 2
description: Use when querying the Obsidian Tasks plugin for tasks by due date, scheduled date, start date, status, priority, dependencies, heading, or file. Use this instead of vault search or the built-in obsidian tasks CLI command whenever Tasks plugin metadata (📅 ⏳ 🛫 🔺 ⏫ 🔼 🔽 ⏬ 🆔 ⛔) is involved.
---

# Obsidian Tasks Plugin Skill

Query the Tasks plugin's in-memory cache directly via `obsidian eval`. This is the only way to filter by Tasks plugin metadata from the CLI -- the built-in `obsidian tasks` command does not understand date/priority/dependency emoji fields.

The cache exposes a **public scripting API** (stable, documented) on each task. Use these properties rather than internal `_`-prefixed ones. `moment` is available globally for date arithmetic.

## Task Properties

### Dates

Each date field returns a `TasksDate` object. `.moment` is `null` when no date is set.

| Property | Emoji | Meaning |
|----------|-------|---------|
| `task.due` | 📅 | Deadline -- when the task must be done |
| `task.scheduled` | ⏳ | When you plan to work on it (can be before due) |
| `task.start` | 🛫 | Earliest date you can work on it -- task is hidden before this date |
| `task.created` | ➕ | Auto-set creation date (if enabled in settings) |
| `task.done` | ✅ | Date the task was completed |
| `task.cancelled` | ❌ | Date the task was cancelled |
| `task.happens` | -- | Earliest of due/scheduled/start -- use for "what can I work on now?" |

**`TasksDate` methods:**
- `.moment` — Moment.js object, or `null` if no date
- `.format('YYYY-MM-DD')` — formatted string, empty string if null
- `.formatAsDate()` — formatted string, empty string if null
- `.formatAsDate('fallback')` — returns fallback string if null
- `.category.name` — `'Overdue'` | `'Today'` | `'Future'` | `'Undated'` | `'Invalid date'`

> `task.due` is **never null** -- it's always a `TasksDate` object. Check `task.due.moment` or `task.due.category.name === 'Undated'` to test for absence.

### Status

| Property | Type | Notes |
|----------|------|-------|
| `task.isDone` | `boolean` | `true` if type is DONE, CANCELLED, or NON_TASK |
| `task.status.symbol` | `string` | The character between `[` and `]` |
| `task.status.type` | `string` | `'TODO'`, `'IN_PROGRESS'`, `'ON_HOLD'`, `'DONE'`, `'CANCELLED'`, `'NON_TASK'` |
| `task.status.name` | `string` | Display name e.g. `'Todo'`, `'In Progress'` |

**Built-in statuses:**

| Symbol | Name | Type | `isDone` |
|--------|------|------|---------|
| `[ ]` (space) | Todo | `TODO` | false |
| `[/]` | In Progress | `IN_PROGRESS` | false |
| `[h]` | On Hold | `ON_HOLD` | false |
| `[x]` | Done | `DONE` | true |
| `[-]` | Cancelled | `CANCELLED` | true |
| `[~]` | Non-task | `NON_TASK` | true |

Custom statuses (e.g. `[!]` for Important) can be added in Tasks plugin settings and require a CSS snippet or theme for visual styling. They can be assigned any `type` from the list above. Query them by symbol: `task.status.symbol === '!'`

### Priority

| Emoji | Name | `priorityNumber` |
|-------|------|-----------------|
| 🔺 | Highest | 0 |
| ⏫ | High | 1 |
| 🔼 | Medium | 2 |
| (none) | Normal | 3 |
| 🔽 | Low | 4 |
| ⏬ | Lowest | 5 |

Properties: `task.priorityNumber` (number, lower = higher priority), `task.priorityName` (string)

### Dependencies

Tasks supports "Finish to Start" dependencies -- Task A must be done before Task B can start.

| Emoji | Field | Meaning |
|-------|-------|---------|
| 🆔 | `task.id` | Unique ID for this task |
| ⛔ | `task.dependsOn` | Array of IDs this task depends on |

Computed (require passing `allTasks`):
- `task.isBlocked(allTasks)` — true if any upstream dependency is not done
- `task.isBlocking(allTasks)` — true if this blocks another not-done task

### Other Fields

| Property | Type | Notes |
|----------|------|-------|
| `task.description` | `string` | Full text including tags |
| `task.descriptionWithoutTags` | `string` | Text with tags stripped |
| `task.tags` | `string[]` | e.g. `['#project', '#work']` |
| `task.urgency` | `number` | Calculated urgency score |
| `task.isRecurring` | `boolean` | `true` if valid recurrence rule present |
| `task.recurrenceRule` | `string` | e.g. `'every week on Sunday'` |
| `task.lineNumber` | `number` | 0-based -- add 1 for display |
| `task.heading` | `string \| null` | Section heading above the task |
| `task.originalMarkdown` | `string` | Full raw markdown line |

### File Fields

| Property | Example |
|----------|---------|
| `task.file.path` | `'Calendar/Meetings/Test meeting.md'` |
| `task.file.folder` | `'Calendar/Meetings/'` |
| `task.file.filename` | `'Test meeting.md'` |
| `task.file.filenameWithoutExtension` | `'Test meeting'` |

---

## Common Queries

> `moment` is available globally in Obsidian's JS context -- use it for date arithmetic.

### Tasks due today

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.due.category.name === 'Today' && !t.isDone).map(t => ({description: t.description, file: t.file.path, line: t.lineNumber + 1, heading: t.heading})))"
```

### Tasks due today or tomorrow

```bash
obsidian eval code="const tomorrow = moment().add(1,'day').format('YYYY-MM-DD'); JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => (t.due.category.name === 'Today' || t.due.format('YYYY-MM-DD') === tomorrow) && !t.isDone).map(t => ({description: t.description, dueDate: t.due.formatAsDate(), file: t.file.path, heading: t.heading})))"
```

### Overdue (due today or earlier, not done)

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => ['Today','Overdue'].includes(t.due.category.name) && !t.isDone).map(t => ({description: t.description, dueDate: t.due.formatAsDate(), category: t.due.category.name, file: t.file.path})))"
```

### This week (Mon–Sun)

```bash
obsidian eval code="const start = moment().startOf('isoWeek').format('YYYY-MM-DD'); const end = moment().endOf('isoWeek').format('YYYY-MM-DD'); JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.due.moment && t.due.format('YYYY-MM-DD') >= start && t.due.format('YYYY-MM-DD') <= end && !t.isDone).map(t => ({description: t.description, dueDate: t.due.formatAsDate(), file: t.file.path})))"
```

### Next week (Mon–Sun)

```bash
obsidian eval code="const start = moment().add(1,'week').startOf('isoWeek').format('YYYY-MM-DD'); const end = moment().add(1,'week').endOf('isoWeek').format('YYYY-MM-DD'); JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.due.moment && t.due.format('YYYY-MM-DD') >= start && t.due.format('YYYY-MM-DD') <= end && !t.isDone).map(t => ({description: t.description, dueDate: t.due.formatAsDate(), file: t.file.path})))"
```

### This month

```bash
obsidian eval code="const start = moment().startOf('month').format('YYYY-MM-DD'); const end = moment().endOf('month').format('YYYY-MM-DD'); JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.due.moment && t.due.format('YYYY-MM-DD') >= start && t.due.format('YYYY-MM-DD') <= end && !t.isDone).map(t => ({description: t.description, dueDate: t.due.formatAsDate(), file: t.file.path})))"
```

### Actionable today or tomorrow (uses `happens`)

`happens` = earliest of due/scheduled/start. Catches tasks scheduled or starting today even if due later.

```bash
obsidian eval code="const tomorrow = moment().add(1,'day').format('YYYY-MM-DD'); JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.happens.moment && (t.happens.category.name === 'Today' || t.happens.format('YYYY-MM-DD') === tomorrow) && !t.isDone).map(t => ({description: t.description, happens: t.happens.formatAsDate(), due: t.due.formatAsDate('--'), scheduled: t.scheduled.formatAsDate('--'), start: t.start.formatAsDate('--'), file: t.file.path})))"
```

### Not blocked (unblocked, actionable right now)

```bash
obsidian eval code="const all = app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks; JSON.stringify(all.filter(t => !t.isDone && !t.isBlocked(all)).map(t => ({description: t.description, dueDate: t.due.formatAsDate('(none)'), file: t.file.path})))"
```

### By priority (high or above)

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => !t.isDone && t.priorityNumber <= 1).map(t => ({description: t.description, priority: t.priorityName, dueDate: t.due.formatAsDate('(none)'), file: t.file.path})))"
```

### By custom status symbol

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.status.symbol === '!').map(t => ({description: t.description, file: t.file.path, line: t.lineNumber + 1})))"
```

### Tasks in a specific file

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.file.path === 'Calendar/Meetings/Test meeting.md').map(t => ({description: t.description, isDone: t.isDone, line: t.lineNumber + 1})))"
```

### Tasks in a folder

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.file.folder.startsWith('Calendar/Meetings/') && !t.isDone).map(t => ({description: t.description, file: t.file.path, dueDate: t.due.formatAsDate('(none)')})))"
```

---

## Query File Context (`query.file`)

When a Tasks query is embedded in a note, `query.file` refers to the note containing the query block. It is always dynamic -- survives renames.

### Properties

| Property | Type | Example |
|----------|------|---------|
| `query.file.path` | `string` | `'People/Alice.md'` |
| `query.file.filename` | `string` | `'Alice.md'` |
| `query.file.filenameWithoutExtension` | `string` | `'Alice'` |
| `query.file.folder` | `string` | `'People/'` |
| `query.file.hasProperty('key')` | `boolean` | Check frontmatter |
| `query.file.property('key')` | any | Read frontmatter value |

Also available in placeholder syntax: `{{query.file.path}}`, `{{query.file.folder}}`, etc.

### Tasks linking to the current note

The Tasks equivalent of Dataview's `contains(outlinks, [[]])`:

```tasks
not done
filter by function task.outlinks.some(link => link.linksTo(query.file))
group by filename
sort by urgency
short
hide tags
```

`link.linksTo(query.file)` matches any task whose description contains a wikilink to the note holding the query. Fully dynamic -- no hardcoded paths needed.

**Done variant:**
```tasks
done
filter by function task.outlinks.some(link => link.linksTo(query.file))
group by filename
sort by done reverse
short
hide tags
```

### `query.allTasks`

All Tasks-tracked tasks in the vault. Used for dependency checks:

```tasks
filter by function !task.isBlocked(query.allTasks)
```

### Link object (`link.linksTo`)

Each item in `task.outlinks` is a `Link` object:

| Property | Type | Notes |
|----------|------|-------|
| `link.destinationPath` | `string \| null` | Full resolved vault path |
| `link.originalMarkdown` | `string` | Raw markdown e.g. `[[Alice]]` |
| `link.displayText` | `string \| undefined` | Alias if set |
| `link.linksTo(target)` | `boolean` | Pass a `TasksFile`, path string, or filename |

---

## Creating Tasks

### Task format

```
- [ ] #todo [description] ➕ YYYY-MM-DD
```

Always start with `#todo` (global filter -- tasks without it are invisible to the plugin). Add the created date `➕` manually when creating via file edit; the plugin only auto-adds it when using the Tasks modal.

Optional fields -- append after the description in any order:

| Field | Syntax | Example |
|-------|--------|---------|
| Due date | `📅 YYYY-MM-DD` | `📅 2026-05-15` |
| Scheduled date | `⏳ YYYY-MM-DD` | `⏳ 2026-05-12` |
| Start date | `🛫 YYYY-MM-DD` | `🛫 2026-05-10` |
| Priority | `🔺` `⏫` `🔼` `🔽` `⏬` | `⏫` |
| Recurrence | `🔁 every ...` | `🔁 every week` |
| Task ID | `🆔 abc123` | `🆔 proj-1` |
| Depends on | `⛔ abc123` | `⛔ proj-1` |

**Full example:**
```
- [ ] #todo Write project proposal ➕ 2026-05-10 📅 2026-05-15 ⏫
```

### How to insert a task at a specific location

The CLI has no "insert after heading" command. Use `Read` + `Edit`:

1. **Read** the target file with the `Read` tool (required before editing)
2. **Edit** to insert the task line after the target heading

```python
# Example: insert after "# Today's top priorities"
old_string = "# Today's top priorities\n"
new_string = "# Today's top priorities\n\n- [ ] #todo My task ➕ 2026-05-10\n"
```

3. **Verify** it appears in the cache:

```bash
obsidian eval code="JSON.stringify(app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks.filter(t => t.file.path === 'path/to/file.md').map(t => ({description: t.description, created: t.created.formatAsDate(), heading: t.heading})))"
```

### Appending to end of a file (simpler, no section targeting)

```bash
obsidian append path="Daily/2026-05-10.md" content="- [ ] #todo My task ➕ 2026-05-10"
```

Or to the current daily note:

```bash
obsidian daily:append content="- [ ] #todo My task ➕ 2026-05-10"
```

---

## Vault Settings To Check

Behavior depends on the Tasks plugin settings in the target vault. Check these before creating or querying tasks:

- **Global task filter** (commonly `#todo`): if set, only tasks containing the filter tag appear in the cache; tasks without it are invisible to the plugin. When creating a task, start the description with the filter tag.
- **Created (➕), done (✅), and cancelled (❌) dates** may be auto-set depending on settings; add ➕ manually when creating tasks via file edit.
- **The global filter tag is excluded from `task.tags`** -- use `task.description.includes('#todo')` or `task.descriptionWithoutTags` (which strips it) if needed.

## Key Gotchas

- **Do not use `obsidian tasks daily todo`** -- it reads from the daily note only and ignores all emoji metadata.
- **`task.due` is never null** -- it's always a `TasksDate`. Check `.moment` or `.category.name === 'Undated'` for absence.
- **`task.isDone` is true for DONE, CANCELLED, and NON_TASK** -- always use `!t.isDone` to find incomplete tasks.
- **`task.lineNumber` is 0-based** -- add 1 when displaying to a user.
- **`task.due.format('YYYY-MM-DD')` returns `''` (empty string) when no date** -- use `.moment` as a null check, not the formatted string.
- **`isBlocked`/`isBlocking` require the full task list** -- pass `app.plugins.plugins['obsidian-tasks-plugin'].cache.tasks` as the argument.
- **Custom statuses require CSS** -- the symbol is stored and queryable, but won't render correctly in Obsidian without a matching CSS snippet or theme.
- **The cache is live** -- no vault scan needed, reflects current state instantly.
