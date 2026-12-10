# Eval comparison

Worked outputs on public samples. Each baseline answers the one-paragraph prompt in that scenario. The baselines were written for this package. They are not a live model transcript. The baseline prompt asks for a clean list and a mapping. It does not mention a sentinel, stable ids, a ticket, or a steward. A prompt that copied the skill rules would score closer.

| Scenario | Path | Skill coverage | Baseline coverage | Skill unique ids | Baseline unique ids | Skill UNMAPPED | Baseline UNMAPPED | Skill determinism | Baseline determinism | Skill MECE | Baseline MECE | Skill package | Baseline package | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| iso-3166 | source-aligned | pass | fail | pass | pass | pass | fail | pass | fail | pass | fail | pass | pass | skill |
| iso-4217 | upstream | pass | fail | pass | pass | pass | fail | pass | fail | pass | fail | pass | fail | skill |
| sic-naics | business-rules | pass | fail | pass | pass | pass | fail | pass | fail | pass | fail | pass | fail | not clear |
| fhir-gender | upstream | pass | pass | pass | pass | pass | fail | pass | pass | pass | fail | pass | fail | skill |
| gs1-gpc | source-aligned | pass | fail | pass | pass | pass | fail | pass | fail | pass | fail | pass | pass | skill |
| customer-status | business-rules | pass | fail | pass | pass | pass | fail | pass | fail | pass | fail | pass | fail | skill |

## iso-3166

The skill wins coverage, the residue, determinism, and the rubric. It ties on unique ids and the package column, because a steward and a ticket are not required on the source-aligned path. The baseline uses UK as the code and drops N/A, XX, Europa, and the blank. The sample is five countries, not the full ISO 3166 list.

## iso-4217

The skill wins the residue, determinism, the rubric, and the change request. It ties on unique ids. The baseline maps the bare dollar sign to USD and the word pound to GBP, and it invents a code for BTC. A plain prompt can still name the real alphabetic codes. The sample is not the full ISO 4217 list.

## sic-naics

The skill passes the contract: one row per literal, candidates in the note, 2002 codes only, and a steward role. The baseline repeats each split SIC once per later-vintage target and drops the junk literals. That bridge is closer to the Census file, and the one-row rule cannot hold it. The skill does not clearly beat the baseline for a loader that needs every Census pair.

## fhir-gender

The skill wins the residue, the rubric, and the ticket plus workshop. It ties on coverage, unique ids, and determinism. The four FHIR codes are small enough that a plain prompt keeps them. The baseline stores N/A, a blank, and nonbinary as if they were exact members of the value set.

## gs1-gpc

The skill wins coverage, the residue, determinism, and the rubric. It ties on unique ids and the package column. The baseline invents a ham code, drops the GTIN and the misc literal, and maps bare milk onto the perishable brick. The codes are published examples, not the full GPC.

## customer-status

Synthetic extract, labelled as such. The skill wins coverage, the residue, determinism, the rubric, and the steward line. It ties on unique ids. The baseline keeps Lead beside Prospect, Customer beside Active, and Blocked in the same list, and it numbers the rows in display order.

## Open questions

OKF v0.3 does not define `code_list` or `sort_order`. The specification says producers should prefix their own keys, for example `x-mece-code-list`. v0.1 writes the unprefixed names because the adapter's public shape uses them, and a consumer must not reject unknown keys.

A many-to-many concordance cannot be a function of one target id. v0.1 keeps one row and parks the split on UNMAPPED. A bridge adapter with many rows per source is not built.

These samples are the observed literals, not the full ISO, NAICS, FHIR, or GPC publications. A new vintage of a standard is a new list.

Whether a data-quality event fails a build is local policy. The SQL check returns rows and does not raise.

Blank id mode is specified and checked on the contract example. It is not a full public scenario.

Aligning `mece-taxonomy` ids and sort order with this contract is a later change. This package does not edit that skill.
