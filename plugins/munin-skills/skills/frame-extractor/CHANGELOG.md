# Changelog

## v4 — 2026-07-15
Migrated to the Munin-Skills marketplace. Bundled `scripts/fetch_frames.py` (previously shared from a sibling video-summarizer skill) so the skill is self-contained; script paths are now relative to the skill folder. Stripped vault-specific frontmatter and generalized user references.

## v3 — 2026-05-17
Added crop-zoom capability to Step 4. New script `scripts/crop_storyboard.py` (requires Pillow) crops a storyboard region using normalized 0-1 coordinates and saves to a temp file for Read tool inspection. Step 4 guidance now instructs selective use for dense frames (code, small UI text, data tables) where verbatim accuracy matters.
Source: Anthropic crop tool cookbook (multimodal-crop-tool).

## v2 — 2026-05-17
Added analytical priming to Step 4: row-by-row scan, per-frame analysis for dense content (code, small text, data tables), step-by-step thinking before writing each observation, verbatim quoting of on-screen text.
Source: Anthropic multimodal best practices cookbook.
Also added `minimum_three_visual_observations` assertion to evals 1, 2, 3, and 5 in `evals/evals.json`.

## v1 — 2026-05-08
Initial version. Five-step workflow: dependency check, run fetch_frames.py, read storyboard, return visual observations, clean up. Shared script with youtube-video-summarizer.
