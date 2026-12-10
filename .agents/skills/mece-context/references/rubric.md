# Rubric

Reuse the MECE checks from `mece-taxonomy`, adapted for a code list that may be long and may never appear on a five-second form. Score the list you are about to emit. A Review or a Fail is a warning you must show. Do not hide it by dropping the row.

## What carries over

| Taxonomy check | Here |
|---|---|
| B. Mutual exclusivity | Mutual exclusivity. No two active values should receive the same record. Name the pair when they would. |
| C. Exhaustiveness | Exhaustiveness of the declared domain. Every observed source literal has one crosswalk row. A realistic concept in scope has a value row or an explicit `UNMAPPED` reason. |
| D. Label clarity | Label clarity. The definition is enough to apply the value. A standard name may be longer than three words. |
| E. AI compatibility | Folded into label clarity. A model must be able to apply the definition without a second guess. Name the ambiguous pair. |
| F. Other projection | `UNMAPPED` is the residue. There is no percentage. A literal with one home must not sit in `UNMAPPED`. A literal with several homes must sit there until a steward names a primary. |
| A. Option count | Not a cap. Reference lists are often longer than six. If this list is also a UI dropdown, say that `mece-taxonomy` is the workshop skill, and do not force the list down to six values in this run. |

## What this skill adds

**One dimension.** The list is one concept: country, or currency, or commercial status. Not country-and-currency. Not commercial status and credit block. If the source mixes two dimensions, map the foreign dimension to `UNMAPPED`, name the second list, and do not build it.

**Stable ids.** Non-blank ids are unique. `sort_order` is not the id. Deprecated ids are still reserved. Blank ids appear only in blank mode. The style line matches the rules in [contract.md](contract.md). A rerun with the same inputs returns the same ids.

## How to record it

Use these words, one per line. Pass, Review, or Fail. On Review or Fail, add an em dash and name the pair or the gap.

```text
Mutual exclusivity: Pass
Exhaustiveness: Pass
One dimension: Pass
Stable ids: Pass
Label clarity: Pass
```

The list passes only when all five are Pass. Show the lines either way.

Do not claim an ISO 25964 thesaurus, a SKOS file, or a measured fill-rate. You may repeat a count they gave you.
