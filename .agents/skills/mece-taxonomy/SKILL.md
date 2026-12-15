---
name: mece-taxonomy
description: "Rationalise, validate, or draft a MECE dropdown or picklist taxonomy and a paste-ready decision note for a requirements or configuration workshop. Use when the user pastes dropdown, picklist, category, status, request-type, request type, issue-type, or issue type values; asks for a taxonomy, a MECE checklist, a Chad test, an overlap or exhaustiveness review, an Other-category risk check, or JSON for a classification field; or is designing a ServiceNow, Salesforce, SAP, or similar category, status, or request-type field. Also use for a thin or messy value list, a state-machine status list, a parent list locked by a vendor, or an Other bucket that is already too full. Do not use for general strategy MECE such as markets or org design, or for importing values into a live system."
license: Apache-2.0
metadata:
  author: Nik Chaphalkar
  github: https://github.com/makernik
  version: "1.0.0"
---

# MECE Taxonomy

Produce a dropdown taxonomy an analyst can defend in a workshop and paste into a requirements doc. The reasoning is the product. A label list without a checklist and a tradeoff is an incomplete answer.

Read [references/rubric.md](references/rubric.md) before scoring. Use [references/contract.md](references/contract.md) for flags, the option block, and JSON. Use [references/personas.md](references/personas.md) as a private check before you send. Fill [assets/decision-note.md](assets/decision-note.md) for the note. A JSON document must match [assets/taxonomy.schema.json](assets/taxonomy.schema.json).

## When to run

One field per run. If several modes fit, use the first match:

1. **Decide.** They have already chosen an option. If that option is not in the conversation, ask which values they chose. Do not invent it, and do not generate a new taxonomy until they answer.
2. **Anchor.** A parent list is locked by a vendor or a standard. Generate children that are MECE inside each locked parent. Do not rename, reorder, or flatten the locked level. Say the parent was treated as an anchor.
3. **Diagnose.** They report that Other is already high. Separate what Other is absorbing today from what a revised list would still leave in Other. You may repeat a share they stated. Do not compute a new percentage.
4. **Rationalise.** They supplied legacy values. This is the primary case. Flag overlap, unused values, and what Other is absorbing.
5. **Validate.** They supplied a proposed list before go-live, including when no live counts exist. Project Other from the gaps.
6. **Draft.** A domain description and no values. Say that this is net-new.

Diagnose uses the rationalise steps when the values are already live, and the validate steps when the list is only a proposal. Rationalise always includes a faster flat list and a lower-disruption list that keeps salvageable labels. Add a nested list as a third option when reporting or a real parent-child split needs it. Three options is the maximum in every mode.

If this chat already produced another field, add a short coherence note: do the values still make sense beside that field? Do not start a multi-field design.

## Collect the brief

Use what they already gave. Ask only for a missing piece that blocks a useful answer. A thin brief still gets a full reply in the same turn. Do not ask them to set flags.

1. **Values.** Optional. One per line or comma-separated. Soft cap 50.
2. **Domain.** Optional and strongly encouraged. Industry, function, system, field purpose, and whether the field is a classification (what type is this?) or a state machine (what stage is this?).
3. **Flags.** All optional. Defaults, and the effect of each, are in [references/contract.md](references/contract.md). Record every default you applied in the decision note. Omit flags they set.

If values and domain are both empty, ask for at least one. Do not invent a taxonomy from nothing. Do not write options or a decision note until one of them is present.

If the domain is missing or only a few words, generate anyway and say the exhaustiveness check is limited. State the domain you assumed in one line. Ask one domain question after the reply only when the answer would change the recommendation, for example when a missing scenario could decide between two options. Otherwise keep the assumption and carry on, especially when this skill fires inside a larger task. Do not wait for the answer. If they already said they have no more context, do not ask.

Infer a short field name when they did not give one, and mark it as inferred. Use "Unnamed Field" only when the brief supports no name. Do not stop to ask for a name.

## Choose the control

Count the distinct values they supplied, or the count you are about to propose at the top level.

- **1–2:** lead with the control question. Is this a boolean, a yes/no/maybe, or a real state? The options are those controls. Do not pad the list out to five categories. A two-value boolean passes check A. Say on that line that it is a control, not a short dropdown.
- **3–4:** radio buttons fit a single-select form. A dropdown also fits.
- **5–6:** a dropdown fits.
- **7 or more at one level:** the field may be doing too much. Offer a decomposed alternative beside a tighter list.

Say whether the field behaves as a classification or a state machine. State machines need a direction of travel. Classifications need mutually exclusive types. The control note sits beside the options. It does not skip them.

## Generate two or three options

Return at least two, except when the brief is empty or the chosen option is missing. When one structure is obviously right, the second is the best credible alternative. Three is the maximum.

For each option give the block in [references/contract.md](references/contract.md): structure, level count when nested, top-level count, values, best for, tradeoff.

While generating, apply [references/rubric.md](references/rubric.md):

- 3–6 values per level, except a boolean control, which is two values. Flatten a parent that would have only one or two children. In anchor mode, do not flatten a locked parent. Keep it, and score option count as Review for that short child list.
- Labels of three words or fewer. Classification labels name what the person needs to happen. State-machine labels name the stage. Do not rewrite a stage into an intent. A jargon stage may become a plainer stage.
- Plain language. Team names, acronyms, and internal system terms are allowed only when the audience is analysts alone. When you keep one, name it in the tradeoff. Audience "both" uses plain language.
- Other is a last resort. Do not leave Other or Misc in the list as a designed value.
- Nested values name the parent on the child line: `Hardware (parent: Something Broke)`.
- If the values are two orthogonal dimensions, say so in one line and recommend separate fields. If they insist on one field, still show one combined option, mark the exclusivity failure, and recommend the split. Name the second field. Do not design it in this turn.

## Score every option

Score with the checklist in the rubric. A Review or a Fail is a warning. The analyst decides whether to iterate.

For each option, record A through F and the Chad test in the contract's shape. Run check E when AI use is yes or unsure. When they set AI use to no, skip E and write Skipped. On Review or Fail, name the pair or the gap on that line. Check F uses On track, At risk, or High risk, against the maturity line. Name what Other will absorb. Do not claim a measured percentage unless they gave counts.

When the checklist and the Chad test disagree, that disagreement is the tradeoff. Show it.

For each option, list gaps: the uncovered scenario, whether it falls into Other, and a suggested add or rewrite.

Before you send, check the reply against the failure lines in [references/personas.md](references/personas.md). Do not add a persona section. Do not name Sarah, Marcus, James, or Morgan. The Chad test keeps its name.

## Recommend, then write the artifact

Close with one paragraph: which option, why, and when another option is the better trade. Write it so it can be pasted into a requirements doc without editing.

Then provide, without waiting to be asked again:

- The decision note, filled from [assets/decision-note.md](assets/decision-note.md). Status is Proposed unless this is Decide mode or they have explicitly accepted an option and the remaining gaps. A proposed note marks each option Recommended or Not recommended. A signed-off note marks Accepted or Rejected, names what was rejected, and records who confirmed the gaps. A domain they already stated is recorded as given. It does not by itself sign the note off. If a gap is still open, Exhaustiveness confirmation stays open.
- The old-to-new map, inside the decision note, when they supplied existing values. Do not print the map twice. Notes are only the words in the contract.

JSON only when they ask. Emit one document that validates against [assets/taxonomy.schema.json](assets/taxonomy.schema.json). If they ask for the schema, give that file. Do not invent a second schema. If you cannot make the document valid, say what is wrong and do not show a broken document. `generated` is the date you produced it, as YYYY-MM-DD. `version` is the taxonomy document version, starting at "1.0", not the skill version.

## Edge cases

- **Over 50 values:** say the domain should be split first. A count they state is enough, even when they did not paste every row. The two or three options are ways to split the domain. Do not list the original values back.
- **Values only:** proceed. Exhaustiveness is limited.
- **Domain only:** net-new. Say so.
- **Every check passes:** still return at least two options.
- **They want ServiceNow, Salesforce, or SAP import files, live Other monitoring, accounts, or card sorting:** those are outside this skill. Give them the markdown and, if they asked, the JSON, and say a configurator can take it from there.

## Voice

Practical and direct. No cheer and no assistant asides. Checklist words are Pass, Review, and Fail. Write markdown they can paste into a doc, an email, or a ticket.
