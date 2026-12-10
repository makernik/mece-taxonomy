# Contributing

Thanks for helping analysts get a dropdown they can defend. This repository is the skill plus the checks that keep its contract honest.

## Run the checks

Python 3.11 or newer, with the standard library only:

```bash
python scripts/check_skill.py
python -m unittest discover -s tests -v
```

The script checks frontmatter against the [Agent Skills specification](https://agentskills.io/specification), relative links, the taxonomy JSON Schema and example documents, the briefs in `evals/briefs.json`, the worked replies, and the zip layout. A keyword the schema checker does not implement fails the run, so the schema cannot drift past the checker. The unit tests cover seed SQL escaping, blank ids, slug collisions, crosswalk coverage, and schema dates the fixture checker does not hit.

To write the zip Claude.ai uploads:

```bash
python scripts/check_skill.py --zip mece-taxonomy.zip
```

The archive must contain `mece-taxonomy/SKILL.md`, not a `SKILL.md` at the root of the zip.

The same command also validates `.agents/skills/mece-context/`. That sibling's evals stay in its own folder and out of its zip. A change that only adds the sibling should leave `.agents/skills/mece-taxonomy/` untouched. Pass `--zip-context mece-context.zip` to write the second archive.

## Change the skill

Edit `.agents/skills/mece-taxonomy/`. Keep `name` equal to the folder name. Keep the description specific to dropdown, picklist, category, status, request-type, and issue-type fields. A general strategy framework is out of scope.

If you change a checklist word, a flag value, the decision-note sections, or the JSON shape, update `references/contract.md`, the schema, the worked replies, and this changelog in the same change. The maturity value `optimised` is spelled that way on purpose.

Worked replies live in `evals/outputs/`. Leave them outside the skill folder so they are not shipped inside the zip. If you add a file under the skill folder, add it to `SKILL_FILES` in `scripts/check_skill.py`.

## Report a bad reply

Open an issue with the brief you pasted and what the reply did. A transcript is enough. There is no hosted service behind the skill.

## License

This project is under the Apache License 2.0. By contributing, you agree that your contributions are licensed under the same terms. Copyright for the project remains with Nik Chaphalkar and the contributors retain copyright in their own contributions, as the license describes.
