# Changelog

## v2 — 2026-07-15
Migrated to the Munin-Skills marketplace. Stripped vault-specific frontmatter, generalized user references and vault-specific example paths; gate-pattern examples renamed from AI-OS-specific to generic Obsidian vault patterns (evals updated to match).

## v1 — 2026-05-17

Initial version. Created from the Ralph Wiggum pattern discussed in the "SKILL.md Won. Nobody Noticed." video (Macro Lens). The video argued that the orchestration layer -- which decides which agents run, which skills they read, and which gates they must pass -- is the new locus of software development.

Two patterns formalized: fan-out (different tasks in parallel, each with own skill) and Ralph Wiggum (same task, N agents, keep the one that passes backpressure gates). Baseline test showed the raw model handles fan-out decomposition well but completely misses Ralph Wiggum, has no formal gate structure, and lacks kill/re-run logic for failing agents. Skill written to address exactly those gaps.

AI-OS vault-specific gate patterns added (note_exists, has_required_sections, correct_folder, no_em_dashes, frontmatter_complete) based on the existing youtube-video-summarizer and obsidian-markdown skill conventions.
