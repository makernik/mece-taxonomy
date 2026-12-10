Access Request Type is a classification with a closed domain: new access, a change to existing access, and removal. Shared mailboxes and hardware are out of scope, as stated. Three values fit radio buttons on a single-select form. A dropdown also fits.

Option A
Structure: Flat
Top level: 3
Values:
  1. New Access
  2. Change Access
  3. Remove Access
Best for: Employees who already know whether they need an account, a change, or a removal.
Tradeoff: A time-boxed or contractor request has no label of its own.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Pass
  C. Exhaustiveness: Pass
  D. Label clarity: Pass
  E. AI compatibility: Skipped — AI use was set to no.
  F. Other projection: On track — shared mailboxes and hardware are refused rather than filed here, so the named residue stays small.

Chad test
  First try: yes. The three labels match the three requests the desk accepts.
  Hesitation: none inside the declared domain.
  Jargon: none.
  Scroll: no.

Gaps
  - Temporary or contractor access. Out of the stated domain. Likely refused, not filed. Add it only if the desk actually grants it.
  - Shared mailboxes and hardware. Named in the brief as out of scope. They need a different form, not a fourth value here.

Option B
Structure: Flat
Top level: 4
Values:
  1. New Access
  2. Change Access
  3. Remove Access
  4. Temporary Access
Best for: A desk that also grants time-boxed or contractor access.
Tradeoff: The brief says the team does not take requests beyond the three, so this value sits empty or becomes a junk drawer.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Review — "Temporary Access" versus "New Access" for a contractor who needs an account.
  C. Exhaustiveness: Review — temporary access is outside the domain they stated, so the value has no agreed tickets.
  D. Label clarity: Pass
  E. AI compatibility: Skipped — AI use was set to no.
  F. Other projection: At risk — Temporary Access absorbs "I'm not sure which of the three".

Chad test
  First try: yes for the original three, no once Temporary Access is on the list.
  Hesitation: "Temporary Access" versus "New Access".
  Jargon: none.
  Scroll: no.

Gaps
  - Contractor account that is also new. Sits in both Temporary Access and New Access. Keep Option A unless time-boxed access is a real queue.
  - The original three remain covered. Nothing in the stated domain moves to Other.

## Recommendation

Use Option A. The three labels match the only requests this desk handles, the checklist passes, and radio buttons fit the count. A dropdown also fits if the form pattern is already a dropdown. Use Option B only when time-boxed or contractor access is actually in scope. Until someone accepts Option A, this note stays a proposal.

## Decision note

# Taxonomy decision — Access Request Type

**Status.** Proposed

**Field name.** Access Request Type, taken from the brief.

**Domain.** Employees ask IT for account access. Classification, not a state. The brief limits the desk to new access, a change to existing access, and removal. Shared mailboxes and hardware are out.

**Recommendation.** Use Option A, the same three values, on radio buttons or a dropdown. Use Option B only if time-boxed access is in scope. Adding Temporary Access now would invent a queue the desk said it does not run.

**Considered**

- **Option A — flat, 3 values.** Employees match the label to the only three requests the desk accepts. Time-boxed access has no label. Recommended.
- **Option B — flat, 4 values.** Useful when the desk grants contractor or time-boxed access. That value is outside the stated domain and overlaps New Access. Not recommended.

**Resolved in design**

- **Overlaps consolidated.** None in Option A. The three requests are grant, change, and removal.
- **Gaps filled.** None. The list already matched the domain.
- **Gaps left open.** Temporary access, shared mailboxes, and hardware. The brief places the last two outside this field.
- **Labels rewritten.** None. New Access, Change Access, and Remove Access already say what the person needs.

**Checklist for the chosen option**

- A. Option count: Pass
- B. Mutual exclusivity: Pass
- C. Exhaustiveness: Pass
- D. Label clarity: Pass
- E. AI compatibility: Skipped — AI use was set to no
- F. Other projection: On track — out-of-policy requests are refused rather than filed here

**Chad test.** First try yes. No hesitation inside the declared domain. No jargon. No scroll.

**Control.** Three values fit radio buttons on a single-select form. A dropdown also fits. This field is a classification, not a state machine.

**Defaults used.** None. The brief set hierarchy, audience, AI use, and maturity.

**Exhaustiveness confirmation.** Domain boundaries confirmed in the brief: new, change, and removal only. Shared mailboxes and hardware stay out. The option itself is not accepted yet.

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
| New Access | New Access | kept |
| Change Access | Change Access | kept |
| Remove Access | Remove Access | kept |
