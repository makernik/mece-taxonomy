# MECE Taxonomy

A free [Agent Skill](https://agentskills.io) for business analysts and the people who write requirements or configure picklists. Paste a dropdown, or describe the field, and the agent returns two or three options, a MECE checklist, a plain-language usability check, and a decision note you can paste into a requirements document.

It is for one classification or status field at a time: a ServiceNow category, a Salesforce picklist, an SAP request type, an issue type, a status list. The reasoning is the product. A renamed list with no tradeoff is an incomplete answer.

[mece-context](.agents/skills/mece-context/) is a sibling skill for reference data, master data, crosswalks, and an ontology that feeds an AI context layer. One business domain or data product per run. It does not replace the dropdown workshop above.

There is no hosted app and no account. The agent you already use does the work.

Apache License 2.0. Copyright 2026 Nik Chaphalkar. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Install

The skill folder is [`.agents/skills/mece-taxonomy`](.agents/skills/mece-taxonomy/). `name` in `SKILL.md` matches that folder. Opening this repository is enough for any agent that reads `.agents/skills/` in the project, including Cursor, Codex, Copilot, and Gemini CLI.

For one person, across projects, copy the folder into that agent's skills directory:

| Agent | Project folder | Personal folder |
|---|---|---|
| Cursor | `.agents/skills/` or `.cursor/skills/` | `~/.cursor/skills/` or `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` or `.codex/skills/` | `~/.codex/skills/` |
| GitHub Copilot | `.github/skills/` or `.agents/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` |
| Gemini CLI | `.gemini/skills/` or `.agents/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` |

```bash
cp -R .agents/skills/mece-taxonomy ~/.claude/skills/mece-taxonomy
```

Restart the agent after copying. Claude Code also reads `.claude/skills/mece-taxonomy` inside a single project.

### Claude.ai

Custom skills need code execution. Turn on **Code execution and file creation** under Settings → Capabilities. In the current settings layout that control is labelled **Create and edit files**. Then open Customize → Skills, choose **+**, and upload a zip.

The zip has to open onto the skill folder. A `SKILL.md` sitting at the root of the zip is ignored.

```bash
python scripts/check_skill.py --zip mece-taxonomy.zip
```

The same archive, built by hand:

```bash
cd .agents/skills
zip -r mece-taxonomy.zip mece-taxonomy
```

Upload belongs to your user. On Team and Enterprise plans an owner can also provision a skill for the organization. Menu names move; the current steps are in [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

Publishing a GitHub Release runs the same zip build and attaches `mece-taxonomy.zip` to the release. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Use it

Paste the current values, or describe the field. A short brief is enough to start. A stronger one produces a sharper exhaustiveness check. One field per conversation turn.

```text
Field: Category, on a ServiceNow incident form for a manufacturing helpdesk.
Values: Incident, Problem, Issue, Request, Question, How-to, Access, Other
Other is about a quarter of tickets. We report this to the leadership team.
```

An abbreviated reply looks like this. The full reply also scores every option, runs the Chad test, lists the gaps, maps each old value to its new home, and fills a proposed decision note.

```text
Category is a classification, not the incident's state. Eight values at one
level means the field may be doing too much. Other is about a quarter of
tickets. Incident, Problem, and Issue are the same report.

Option A
Structure: Flat
Top level: 5
Values:
  1. Something Broke
  2. Access Change
  3. How-to Question
  4. Data Fix
  5. Scheduled Change
Best for: Agents who have to log the ticket in one glance.
Tradeoff: The leadership report cannot split equipment from software.

Recommendation. Use Option A on the form. Use the nested option when the
leadership pack needs the equipment, software, and data split. Keep a
lower-disruption list only when the team cannot rename labels this quarter.
```

The worked full reply for this brief is [evals/outputs/servicenow-category.md](evals/outputs/servicenow-category.md).

Ask for JSON when a configurator needs a document it can read. The document matches [taxonomy.schema.json](.agents/skills/mece-taxonomy/assets/taxonomy.schema.json). Ask for that schema file if you want the schema itself. The agent does not invent a second one.

Flags you can set, all optional: hierarchy (`flat`, `nested`, or `either`), audience (`end users`, `analysts`, or `both`), AI use (`yes`, `no`, or `unsure`), and maturity (`new`, `established`, or `optimised`). Leave them unset and the reply records the defaults it used.

## What it will not do

- Import values into ServiceNow, Salesforce, SAP, or any other system. You hand the markdown, and the JSON if you asked for it, to a configurator.
- Read live ticket volumes, watch Other after go-live, or keep accounts. The decision note ends with a watch-list a person can run.
- Design a whole data model in one run. One field. A second field is named when the first one is carrying two dimensions, and it is designed on a later run.
- Sort cards, run a workshop, or replace the analyst who has to accept the gaps.
- Rationalise a market, an org chart, or a strategy. MECE here means a dropdown someone has to pick from under time pressure.
- Claim to be an ISO 25964 thesaurus. It applies the four rules in the rubric.

## Layout

```text
.agents/skills/mece-context/     sibling for reference data and crosswalks
.agents/skills/mece-taxonomy/
  SKILL.md                     steps the agent follows
  references/rubric.md         four rules and the checklist
  references/contract.md       flags, output shape, JSON
  references/personas.md       private pressure tests
  assets/decision-note.md      paste template
  assets/taxonomy.schema.json  schema for the JSON document
evals/                          briefs and worked replies
scripts/check_skill.py          contract checks
tests/test_seed_contract.py     seed SQL, slug, and schema edges
```

## Checks

```bash
python scripts/check_skill.py
python -m unittest discover -s tests -v
```

GitHub Actions runs both commands on every push and pull request. The briefs cover a high-Other category list, a list that should pass, a one-line brief, a messy overlapping picklist, a status field, a vendor-locked parent, a field that mixes two dimensions, an empty brief, a list past 50 values, a yes/no field, a decision with no option in the conversation, and a request for JSON.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The changelog is [CHANGELOG.md](CHANGELOG.md).

## Author

Nik Chaphalkar — [makernik](https://github.com/makernik)

## License

Copyright 2026 Nik Chaphalkar

Licensed under the Apache License, Version 2.0. You can use, modify, and share this skill, including in commercial work. Keep the copyright and license notices.
