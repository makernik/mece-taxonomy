# Core contract

Format-neutral. Adapters in [adapters.md](adapters.md) only project these rows. Shared design with `mece-taxonomy`: an id is not a display position. This skill does not change that sibling's files.

## Value row

| Column | Required | Rule |
|---|---|---|
| `id` | Yes, except blank mode | Stable identity. Unique among non-blank ids. Never reused. May be blank when the source assigns it. The sentinel is never blank. |
| `label` | Yes | The words a person reads. |
| `sort_order` | Yes | Display position. Unique inside the list. Independent of `id`. Use gaps of 10. `UNMAPPED` is 9000. |
| `definition` | Yes | One or two sentences an applier can use without asking. |
| `parent_id` | No | An `id` in this same list, or blank. One hierarchy is still one dimension. |
| `status` | Yes | `active` or `deprecated`. |

`UNMAPPED` is a required active row. Label `Unmapped`. Definition: no target in this list; do not guess. It is the residue. It is not a business category.

## Id modes

**Generate.** The id is a pure function of the inputs below. A rerun with the same inputs returns the same ids.

**Preserve and append.** Keep every id they already supplied. New rows use the chosen style. Do not renumber kept ids when the list is reordered.

**Blank.** Leave `id` empty. `sort_order`, `label`, `definition`, and `status` are still filled. Crosswalk `target_id` is empty for mapped rows, because the source has not assigned it. `UNMAPPED` stays the literal `UNMAPPED`.

### Styles

State the style and the reason in one line.

- **Short code.** The published code (`US`, `USD`, a NAICS code, a GPC brick, a FHIR code). Preserve it. Do not zero-pad a code the standard does not pad. Do not invent a second code.
- **Slug.** Fallback. Casefold the label. Keep ASCII letters and digits. Turn every other character into a hyphen. Collapse repeated hyphens. Strip hyphens from the ends. If two labels produce the same slug, the lower `sort_order` keeps the bare slug and the others gain `-2`, `-3` in `sort_order` order. `UNMAPPED` is reserved and is not a slug. If the slug would be `unmapped`, rename the label.
- **UUIDv5.** RFC 4122. Namespace `6ba7b811-9dad-11d1-80b4-00c04fd430c8` (the URL namespace). Name `mece-context/` + list name + `/` + natural key. Natural key is the preserved code, or the slug input if there is no code. The same name always yields the same UUID.
- **Auto-increment integer.** Leave `id` blank. Say the database assigns it. Do not print provisional integers that a reload would change.
- **Blank.** See the mode above.

A new vintage of a standard (a new NAICS year, a new GPC publication) is a new `code_list`. Do not reuse an id whose meaning moved.

## Crosswalk row

| Column | Required | Rule |
|---|---|---|
| `source_system` | Yes | Short stable name of the system that holds the literal. |
| `source_value` | Yes | The literal, unchanged. Blank is allowed and still a row. |
| `target_id` | Yes | An `id` in the value list, or empty only in blank id mode. |
| `match_type` | Yes | One of the types below. |
| `note` | No | Why this match, including information the match drops. |

Each pair (`source_system`, `source_value`) appears once. Coverage is 100 percent of observed pairs. Do not drop a literal because it is junk.

| `match_type` | When | `target_id` |
|---|---|---|
| `exact` | Same concept, same surface form as the label or the code | That id |
| `synonym` | Same concept, different surface form, including another language or a local code | That id |
| `narrower` | The source is a real subset of the target. The note states the loss. | That id |
| `broader` | The source is broader, and one child is still a fair single target. The note names the children that were not chosen. | That id |
| `many-to-one` | Distinct source concepts are collapsed on purpose. | That id |
| `related` | Associated, and a weak substitution. The note says it is weak. | That id |
| `one-to-many` | More than one target is correct and nobody has named a primary. | `UNMAPPED` |
| `unmapped` | No target in this list. | `UNMAPPED` |

Do not use `unmapped` or `one-to-many` with any other target. Do not target a `deprecated` id. Candidate ids for a split go in the note, separated by spaces.

## Data-quality event

One row per residue or failed check. This is the record:

| Column | Meaning |
|---|---|
| `list_id` | The list name. |
| `source_system` | From the crosswalk, or blank on a list-level failure. |
| `source_value` | From the crosswalk, or blank on a list-level failure. |
| `target_id` | Usually `UNMAPPED`. |
| `reason` | `unmapped`, `one-to-many`, or `failed-check`. |
| `detail` | The note, or the check that failed. |

`failed-check` covers a duplicate id, a duplicate source pair, a missing `UNMAPPED` row, a target that is not in the list, a `parent_id` that is not in the list, and a match type whose target breaks the table above.

The SQL check returns these rows. It does not raise and it does not delete. Whether a non-empty result fails the build is local policy. Say that in the reply.

## Lifecycle

Apply these when an existing list changes: reorder, rename, deprecate, split, merge.

- **Reorder.** Change `sort_order` only. Ids stay.
- **Rename.** Change `label` only, and the definition if the wording changes but the concept does not. The id stays. A slug id does not change when the label changes; the slug was minted once.
- **Deprecate.** Set `status` to `deprecated`. Keep the id. Do not assign it to a new concept. Point the note at the replacement id. New crosswalk rows must not target it.
- **Split.** Deprecate the old id. Mint new ids. Existing crosswalk rows that used the old id become `one-to-many` with target `UNMAPPED` until a steward assigns each source value.
- **Merge.** Keep one survivor id. Deprecate the others and do not reuse them. Repoint crosswalk rows at the survivor. Use `many-to-one` when the retired concept was actually different.

## Blank-mode shape

Ids the source will assign stay empty. `UNMAPPED` does not.

```csv
id,label,sort_order,definition,parent_id,status
,Prospect,10,A party that has not yet bought.,,active
,Active,20,A party we currently sell to.,,active
UNMAPPED,Unmapped,9000,No target in this list. Do not guess.,,active
```

```csv
source_system,source_value,target_id,match_type,note
crm,Prospect,,exact,Source will assign the id
crm,N/A,UNMAPPED,unmapped,No target
```

## Worked public samples

`evals/` holds public samples and a written plain-prompt baseline for each. Those files show the contract. They are not proprietary data. Do not paste them into a customer system as if they were that customer's master data.
