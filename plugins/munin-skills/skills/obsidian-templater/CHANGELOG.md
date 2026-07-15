# Changelog

## v6 — 2026-07-15
Migrated to the Munin-Skills marketplace. Removed the vault-specific Template Catalog, Template Selection table, and sub-template inventory; Vault Conventions rewritten as a generic check-the-target-vault list; example paths generalized; eval wikilink example generalized. General Templater/CLI content unchanged.

## v5 — 2026-06-17

Rewrote "Creating Notes from Templater via CLI" into a full "Triggering Templates" section covering: (1) UI Method A — insert into existing note (the two-step process: create note, then "Open insert template modal"); (2) UI Method B — create from template via Command Palette; (3) CLI via `create-from-template` with Windows space warning; (4) a debugging subsection explaining how to surface the real error behind "Template parsing error, aborting" using `dev:debug on` + `dev:console`. Clarified `tp.file.title` behavior for each method.

## v4 — 2026-06-17

Added two Gotchas entries: (1) never call `templater.read_and_parse_template()` or `parse_template()` via `obsidian eval` for diagnostics — these execute the full template including `tp.file.move` side effects; (2) avoid spaces in `file=` value on Windows — PowerShell 5.1 splits on spaces, breaking the filename.

## v3 — 2026-05-20

Added Post-event Review Template row to Template Catalog. Template lives at `Efforts Templates/Post-event Review Template.md`. Differs from Subproject Template: no Tasks, Meetings, or Log sections; adds Start/Stop/Continue, Participant Feedback, and 30-day Action Items.

## v2 — 2026-05-20

Added "Creating Notes from Templater via CLI" section documenting `obsidian templater:create-from-template`. Key findings from live execution creating I&T Kundevent 2026 project:
- `templater:create-from-template` is the correct command (not `obsidian create ... template=`)
- On Windows, must be called via PowerShell tool — Bash tool returns exit code 127
- `tp.system.prompt()` dialogs still open in Obsidian UI; CLI does not bypass them
- After creation, wikilink properties must be set via Edit tool, not property:set

Added two new Gotchas entries covering the `create` vs `templater:create-from-template` confusion and the Windows Bash/PowerShell distinction.

## v1 — 2026-05-08

Initial version. Templater syntax reference, template catalog, composition patterns, and gotchas.
