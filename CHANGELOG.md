# Changelog

All notable changes to this skill are documented here. The version matches `metadata.version` in `SKILL.md`.

## Unreleased

- README install section rewritten: Claude.ai zip steps first, then one copy-paste block per tool for Claude Code and Cursor (macOS, Linux, and Windows PowerShell). Other tools moved into a collapsed section.
- `mece-taxonomy` asks its one domain question only when the answer would change the recommendation. Otherwise it states the assumed domain and carries on.
- `mece-context` is labelled beta in the README and in its own description. `mece-taxonomy` is the production skill.

## 1.0.0 - 2026-11-26

First public release. The unpublished working copy was 0.1.0. 1.0.0 is the first version whose output contract is stable enough to publish: modes, flags, checklist words, the decision note, and the taxonomy JSON document.

- Locked the mode order when a brief fits more than one mode. A live list with a high Other share is Diagnose and still gets the rationalise options, including a lower-disruption list and an old-to-new map.
- A decision note is Proposed until the analyst chooses an option and confirms the remaining gaps. A domain they already stated is recorded, and it does not by itself sign the note off.
- Added `assets/taxonomy.schema.json`. JSON is a document that validates against that schema. Asking for the schema returns that file.
- Nested values name the parent on the child line. A locked parent is not flattened.
- State-machine labels stay stages. A jargon stage may become a plainer stage. Analyst jargon is allowed only when the audience is analysts alone.
- A one- or two-value field offers boolean or tri-state controls instead of a padded category list. A two-value boolean passes the option-count check.
- A thin or values-only brief still gets a full reply in the same turn, with exhaustiveness marked limited.
- Old-to-new notes are `kept`, `merged`, `renamed`, `dropped`, `absorbed by Other`, and `split`.
- Added briefs, worked replies, and `scripts/check_skill.py` so the contract can be checked without a model call.

## mece-context 0.1.0 - 2026-11-29

Thin first cut of the sibling skill for reference data, master data, and crosswalks. The taxonomy skill stays 1.0.0. This entry is not a new taxonomy version.
