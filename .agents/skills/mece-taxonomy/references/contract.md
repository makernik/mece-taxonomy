# Input and output contract

## Flags

Leave a flag at its default when the user does not set it. Record the defaults you applied in the decision note. Omit flags they set.

| Flag | Values | Default | Effect |
|---|---|---|---|
| Field name | free text | Infer a short name from the domain or the values, else "Unnamed Field". Mark an inferred name as inferred. | Always set before the reply is finished. Taxonomy generation does not stop to ask for it. JSON uses this name. |
| Hierarchy | flat, nested, either | either | Constrains structure, or leaves it open |
| Audience | end users, analysts, both | both | End users and both require plain labels. Analyst jargon is allowed only when the audience is analysts alone, and then the tradeoff names it. |
| AI use expected | yes, no, unsure | unsure | yes and unsure run checklist E. no skips E and the line says Skipped. |
| Maturity | new, established, optimised | new | Other warning line: 15%, 10%, 5%. The spelling is `optimised`. |

A useful domain sentence covers any of: industry, function, system or platform, field purpose, and whether values are types or stages. Two or three of those are enough. A missing or thin domain means the exhaustiveness check is limited and the gap analysis stays generic. Generate in the same turn anyway.

## Option block

Use this shape for every option. Checklist words for A–E are Pass, Review, and Fail. Check E may also be Skipped. Check F uses On track, At risk, or High risk. On Review, Fail, Skipped, and every F line, add an em dash and name the pair, the gap, or the reason. The labels in the sample only show the shape. Take real labels from the user's domain.

```text
Option A
Structure: Flat
Top level: 5
Values:
  1. Access Needed
  2. Something Broke
  3. New Feature Request
  4. Data Update
  5. How-to Question
Best for: Agents who must log the ticket in one glance.
Tradeoff: Reporting cannot split hardware failures from software failures.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Review — "Something Broke" versus "How-to Question" when the user is unsure the thing is broken.
  C. Exhaustiveness: Review — access removal and a scheduled change have no home.
  D. Label clarity: Pass
  E. AI compatibility: Review — "Something Broke" versus "How-to Question".
  F. Other projection: At risk — removal requests and scheduled changes land in Other.

Chad test
  First try: yes for the common four.
  Hesitation: "Something Broke" versus "How-to Question".
  Jargon: none.
  Scroll: no.

Gaps
  - Access removal. Likely in Other. Add "Access Change" or widen "Access Needed".
  - Scheduled change. Likely in Other. Separate field, or accept the loss and say so.
```

A nested option adds `Levels: N` after `Structure` and names the parent on every child line:

```text
Structure: Nested
Levels: 2
Top level: 3
Values:
  1. Something Broke
    - Hardware (parent: Something Broke)
    - Software (parent: Something Broke)
    - Network (parent: Something Broke)
  2. Access Needed
  3. How-to Question
```

## Recommendation

One paragraph. Name the option, the reason, and the condition under which a different option is the better trade.

## Old-to-new map

Include this inside the decision note when the user supplied existing values. One row per old value. Do not print a second copy of the table.

| Old value | New home | Note |
|---|---|---|
| Incident | Something Broke | renamed |
| Problem | Something Broke | merged |
| Issue | Something Broke | merged |
| Request | Scheduled Change; Data Fix | split |
| Other | — | dropped |

Notes are only: `kept`, `merged`, `renamed`, `dropped`, `absorbed by Other`, `split`.

`split` means one old value now lands in more than one new value. List each destination in New home, separated by a semicolon. `dropped` means the old value is not a designed value in the new list. Residue is not a designed value, so Other and Misc are dropped rather than kept.

## Decision note

Fill [assets/decision-note.md](../assets/decision-note.md). It must name every option considered, the one recommended, the ones not taken and why, the overlaps consolidated, the gaps filled or consciously left, the checklist for the chosen option, and the Chad test.

Status is Proposed until they choose an option and confirm the remaining gaps. Proposed options are marked Recommended or Not recommended. A signed-off note marks Accepted or Rejected.

## JSON

Only when the user asks. The document must validate against [assets/taxonomy.schema.json](../assets/taxonomy.schema.json) and the tree rules below. If they ask for the schema, give that file. Do not invent a second schema. If you cannot make the document valid, say what is wrong and do not show a broken document.

```json
{
  "field_name": "Request Type",
  "field_type": "dropdown",
  "structure": "nested",
  "version": "1.0",
  "generated": "2026-10-11",
  "values": [
    {
      "id": "01",
      "label": "Access Needed",
      "parent": null,
      "children": []
    },
    {
      "id": "02",
      "label": "Something Broke",
      "parent": null,
      "children": [
        { "id": "02a", "label": "Hardware", "parent": "02", "children": [] },
        { "id": "02b", "label": "Software", "parent": "02", "children": [] },
        { "id": "02c", "label": "Network", "parent": "02", "children": [] }
      ]
    },
    {
      "id": "03",
      "label": "How-to Question",
      "parent": null,
      "children": []
    }
  ]
}
```

`field_type` is one of `dropdown`, `boolean`, `tri-state`, `radio`. `structure` is `flat` or `nested`. `version` is the taxonomy document version. A first cut is `"1.0"`. It is not the skill version. `generated` is the day you produced the document, as `YYYY-MM-DD`.

Tree rules, checked together with the schema:

- Every node has `id`, `label`, `parent`, and `children`.
- Ids are unique in the document.
- Top-level `parent` is null. A child's `parent` is its parent `id`, and the child is listed in that parent's `children`.
- `flat` means every `children` array is empty. `nested` means at least one node has children.
- The labels in this example show the shape. Take real labels from the user's domain.

## Coherence note

When an earlier field from this skill is in the conversation, add three or four lines: where the two fields duplicate a distinction, and where a value on one field has no sensible pairing on the other. Do not redesign the earlier field unless they ask.
