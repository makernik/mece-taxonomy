# Taxonomy decision — [Field name]

**Status.** [Proposed or Signed off. Proposed is the recommendation. Signed off means they chose an option and confirmed the remaining gaps.]

**Field name.** [Given, or inferred. If you inferred it, say so.]

**Domain.** [One or two sentences: what the field classifies, the system, and whether values are types or stages. Say when the domain is thin and exhaustiveness is limited.]

**Recommendation.** [Option, and one paragraph on why. State when a different option is the better trade.]

**Considered**

- **Option A — [flat or nested, N values].** [Best for.] [Tradeoff.] [Recommended, not recommended, accepted, or rejected, and why.]
- **Option B — [flat or nested, N values].** [Best for.] [Tradeoff.] [Recommended, not recommended, accepted, or rejected, and why.]
- **Option C —** include only if a third option was generated.

**Resolved in design**

- **Overlaps consolidated.** [Pairs, and what they became.]
- **Gaps filled.** [What was added.]
- **Gaps left open.** [What Other will still absorb, and who accepts that.]
- **Labels rewritten.** [From, to, and why.]

**Checklist for the chosen option**

- A. Option count: [Pass / Review / Fail]
- B. Mutual exclusivity: [Pass / Review / Fail] — [pairs, if any]
- C. Exhaustiveness: [Pass / Review / Fail] — [gaps, if any]
- D. Label clarity: [Pass / Review / Fail]
- E. AI compatibility: [Pass / Review / Fail / Skipped] — [pairs, or why it was skipped]
- F. Other projection: [On track / At risk / High risk] — [what Other absorbs]

**Chad test.** [First try, hesitation, jargon, scroll.]

**Control.** [Dropdown, radio, boolean, tri-state, or split the field. One sentence, and whether the field is a classification or a state machine.]

**Defaults used.** [Hierarchy, audience, AI use, maturity, for flags left at the default. Write None when they set every flag.]

**Exhaustiveness confirmation.** [Domain as they stated it. Gaps still open, or the name of the person who confirmed them and what they accepted. A stated domain does not by itself sign the note off.]

**What to watch after go-live**

- Other above [15% / 10% / 5%], matching maturity [new / established / optimised]
- Two values with near-identical volume
- People asking which option to pick
- The first value winning because it is first
- Analysts hesitating during triage

**Old to new**

| Old value | New home | Note |
|---|---|---|
| [old] | [new] | [kept / merged / renamed / dropped / absorbed by Other / split] |

Omit the Old to new section when there were no existing values. Do not repeat the table elsewhere in the reply.
