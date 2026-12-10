Yes and No is a boolean control. It is not a classification taxonomy, and it is not a state machine. The brief does not say what the question asks, so the exhaustiveness check is limited.

Option A
Structure: Flat
Top level: 2
Values:
  1. Yes
  2. No
Best for: A question that really has only two answers.
Tradeoff: Someone who does not know yet has to guess.

Checklist
  A. Option count: Pass — boolean control, not a short dropdown.
  B. Mutual exclusivity: Pass
  C. Exhaustiveness: Review — the question is unnamed, so a third answer may exist.
  D. Label clarity: Pass
  E. AI compatibility: Pass
  F. Other projection: On track — a boolean has no Other value. An unsure answer has nowhere to go, which is the tri-state trade.

Chad test
  First try: yes, once the question itself is clear.
  Hesitation: none between Yes and No.
  Jargon: none.
  Scroll: no.

Gaps
  - The question text is missing. The labels cannot be tested until someone says what Yes means.
  - An unsure answer. It does not fit. Offer the tri-state if that case is real, rather than adding filler categories.

Option B
Structure: Flat
Top level: 3
Values:
  1. Yes
  2. No
  3. Not sure
Best for: A yes-or-no question where people will otherwise guess.
Tradeoff: The labels are distinct, and Chad still hesitates, because Not sure becomes the residue.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Pass
  C. Exhaustiveness: Review — Not sure may be the wrong third state. The real third state might be "not applicable".
  D. Label clarity: Pass
  E. AI compatibility: Pass
  F. Other projection: At risk — Not sure absorbs every case that is not a clean yes or no.

Chad test
  First try: no, until the question is known.
  Hesitation: "Not sure" versus guessing Yes or No.
  Jargon: none.
  Scroll: no.

Gaps
  - Not applicable, if that is different from not knowing. Likely dumped into Not sure. Name it only after the question exists.
  - The unnamed question. Both options inherit it. Ask what Yes means before anyone builds the field.

## Recommendation

Use Option A when the question is truly yes or no, and ship it as a boolean rather than a dropdown. Use Option B when a real third answer exists and you can live with Not sure as the residue. Do not expand either option into a longer category list to satisfy a dropdown count. The exhaustiveness check is limited until the question text is known.

## Decision note

# Taxonomy decision — Unnamed Field

**Status.** Proposed

**Field name.** Unnamed Field, inferred. The brief does not say what the question asks.

**Domain.** Two existing answers, Yes and No, and no statement of the question. This is a boolean control, not a classification taxonomy. The exhaustiveness check is limited.

**Recommendation.** Use Option A as a boolean when the question is truly yes or no. Use Option B when people need an explicit third answer. Do not pad either list into a five-value dropdown.

**Considered**

- **Option A — flat, 2 values.** A boolean for a real yes-or-no question. There is no home for "not sure". Recommended when the question is truly binary.
- **Option B — flat, 3 values.** Adds Not sure. That label is distinct and still acts as a residue. Not recommended unless a third answer is real.

**Resolved in design**

- **Overlaps consolidated.** None. Yes and No do not overlap.
- **Gaps filled.** None in Option A. Option B fills "not sure" only if that case is real.
- **Gaps left open.** The question text, and any third state other than not knowing.
- **Labels rewritten.** None. Yes and No stay.

**Checklist for the chosen option**

- A. Option count: Pass — boolean control, not a short dropdown
- B. Mutual exclusivity: Pass
- C. Exhaustiveness: Review — the question is unnamed
- D. Label clarity: Pass
- E. AI compatibility: Pass
- F. Other projection: On track — a boolean has no Other value

**Chad test.** First try yes once the question is clear. No hesitation between Yes and No. No jargon. No scroll.

**Control.** Lead with the control question. Two values is a boolean, not a dropdown. A third real answer is the tri-state in Option B.

**Defaults used.** Hierarchy either, Audience both, AI use unsure, Maturity new.

**Exhaustiveness confirmation.** Still open. The exhaustiveness check is limited until they name the question. The option is not accepted yet.

**What to watch after go-live**

- Other above 15%, matching maturity new
- Two values with near-identical volume
- People asking which option to pick
- The first value winning because it is first
- Analysts hesitating during triage

**Old to new**

Map for Option A, the recommendation.

| Old value | New home | Note |
|---|---|---|
| Yes | Yes | kept |
| No | No | kept |
