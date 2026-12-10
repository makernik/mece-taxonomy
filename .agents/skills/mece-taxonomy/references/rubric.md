# Rubric

Four rules. Apply all of them. A taxonomy can pass mutual exclusivity and exhaustiveness and still fail a person who has five seconds.

## Rule 1 — Five-second rule

Someone selecting a value under time pressure lands on the right one without reading it twice.

- 3–6 values per level, not across the whole tree. A parent with one or two children is flattened into the parent level or expanded until that level has 3–6. A locked parent is the exception: do not flatten it. Score a child list of one or two as Review and name the parent.
- No overlap. If two options feel similar, revise the design or mark the pair.
- Other is spare. Above the maturity line, the categories are missing reality.
- Labels are three words or fewer.
- Language is the user's, not the system's. When the audience is end users or both, skip team names, acronyms, and internal system terms. Those terms are allowed only when the audience is analysts alone, and the tradeoff names them.

## Rule 2 — Intent labels

The unit of a classification label is what the person needs to happen, not the system's internal category.

Avoid labels that overlap and mean something different to every reader:

- Issue
- Problem
- Concern
- Support
- Other, used as the design rather than the residue

Prefer labels that name an intent:

- Access Needed
- Something Broke
- New Feature Request
- Data Update

These examples are a pattern, not a list to copy into every field. Status and state-machine fields name stages ("Waiting on Customer") rather than intents, and they still have to be short, exclusive, and plain. Do not rewrite a stage into an intent.

## Rule 3 — Checklist

Run this on every option before you present it. Record Pass, Review, or Fail for checks A to E. Check F uses On track, At risk, or High risk. Warnings do not block the answer. The analyst decides.

| Check | Pass when |
|---|---|
| A. Option count | Every level has 3–6 values. A boolean control passes with exactly two values; say it is a control, not a short dropdown. A locked parent with one or two children is Review, not a cue to flatten it. |
| B. Mutual exclusivity | No two values would reasonably receive the same record. Name pairs otherwise. |
| C. Exhaustiveness | Every realistic scenario in the declared domain has a home. Name gaps otherwise. Say the check is limited when the domain is missing or thin. |
| D. Label clarity | Three words or fewer, plain language, no instructions required |
| E. AI compatibility | A classifier could tell the values apart. Name ambiguous pairs otherwise. Qualitative only. |
| F. Other projection | Expected Other stays at or under the maturity line, and you can say what would still fall into it |

Check E runs when AI use is yes or unsure. When they set it to no, skip E and write Skipped.

The maturity line for check F:

| Maturity | Other warning line |
|---|---|
| New | 15% |
| Established | 10% |
| Optimised | 5% |

The line is a warning, not a gate. The flag value is the spelling `optimised`. If the analyst overrides the line, the decision note records who accepted the risk and why. On track means the gaps you can name are small. At risk means Other is likely to approach the line. High risk means the gaps are large enough that Other is likely to pass it.

Do not claim a measured percentage unless they gave counts. You may repeat a share they stated. Say "likely" for anything you did not receive as a count, and name the scenarios.

## Rule 4 — Drift, as a watch-list

This skill does not connect to live data. When the taxonomy is for a field that will go live, end the decision note with what to watch. Do not turn this into a dashboard.

- Other above the maturity line: the list is missing reality.
- Two values with near-identical volume for a sustained period: people cannot tell them apart.
- Messages asking which option to pick: labels are ambiguous.
- People repeatedly pick the first value: order is doing the choosing.
- Analysts hesitate during triage: the labels fail inside the team too.

The response to any of these is a small revision of the categories, then this skill again.

## Facets

If a record could honestly sit in more than one branch because the branches are different dimensions (type, severity, and source, for example), say so in one line. Offer orthogonal fields instead of a deeper tree. Do not build the second field unless they ask. If they insist on a single field, show one combined option, mark the exclusivity failure, name the second field, and do not design that second field in this turn.

## What this skill does not claim

ISO 25964 is the international standard for thesauri. Do not claim conformance. If a governance reader asks, say this skill applies the four rules above and is not an ISO 25964 thesaurus.
