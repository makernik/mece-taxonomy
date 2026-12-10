Other is already about a quarter of tickets. That share is above the 15% line for a new list. Category on this incident form is a classification, not the incident's state. Eight values at one level means the field may be doing too much.

What Other is absorbing today: tickets the caller could not place in Incident, Problem, or Issue, and requests that are not clearly Access or How-to. Problem and Issue are the same report as Incident. Question and How-to are the same report.

Option A
Structure: Flat
Top level: 5
Values:
  1. Something Broke
  2. Access Change
  3. How-to Question
  4. Data Fix
  5. Scheduled Change
Best for: Agents who have to log the ticket in one glance.
Tradeoff: The leadership report cannot split equipment from software.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Review — "Something Broke" versus "How-to Question" when the caller is unsure it is broken, and "Data Fix" versus "Something Broke" when a bad record looks like an outage.
  C. Exhaustiveness: Review — plant-floor safety and facilities requests have no home if this desk covers more than IT.
  D. Label clarity: Pass
  E. AI compatibility: Review — "Something Broke" versus "How-to Question".
  F. Other projection: At risk — safety, facilities, and "not sure it is broken" still land in Other.

Chad test
  First try: yes for a broken machine, an access change, a how-to, a bad record, and a planned change.
  Hesitation: "Something Broke" versus "How-to Question", and "Data Fix" versus "Something Broke".
  Jargon: none.
  Scroll: no.

Gaps
  - Safety or facilities, if this desk is the plant desk rather than IT. Likely in Other. Confirm the desk's scope before adding a value.
  - Caller is not sure the thing is broken. Hesitates between Something Broke and How-to Question. Accept that residue, or coach the phrase "start with Something Broke when work has stopped".

Option B
Structure: Nested
Levels: 2
Top level: 4
Values:
  1. Something Broke
    - Equipment (parent: Something Broke)
    - Software (parent: Something Broke)
    - Data (parent: Something Broke)
  2. Access Change
    - Grant Access (parent: Access Change)
    - Change Access (parent: Access Change)
    - Remove Access (parent: Access Change)
  3. How-to Question
  4. Scheduled Change
Best for: Leadership reporting that has to split equipment, software, and data.
Tradeoff: The caller has to pick a child under Something Broke, and a pure data fix is filed as breakage.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Review — "Equipment" versus "Software" when a machine fault is caused by the program, and "Data" versus "How-to Question" when the screen looks wrong because the caller does not know the process.
  C. Exhaustiveness: Review — a request for a brand-new report has no home.
  D. Label clarity: Pass
  E. AI compatibility: Review — "Equipment" versus "Software".
  F. Other projection: At risk — new-report requests, and callers who are not sure it is broken, still land in Other.

Chad test
  First try: yes for access and for a planned change. The breakage branch takes one extra choice.
  Hesitation: "Equipment" versus "Software", and "Data" versus "How-to Question".
  Jargon: none.
  Scroll: no.

Gaps
  - New report or new dashboard. Likely in Other. Add it only if this desk builds reports. Otherwise name the loss.
  - Equipment versus Software on a machine controlled by a program. Likely split across the two children. Keep both, and accept the hesitation in the tradeoff.

Option C
Structure: Flat
Top level: 5
Values:
  1. Incident
  2. How-to Question
  3. Access
  4. Request
  5. Data Fix
Best for: Lower disruption when the team cannot rename labels this quarter.
Tradeoff: Incident, Request, and How-to Question still overlap, so the residue returns under Request.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Fail — "Incident" versus "Request", and "Request" versus "How-to Question".
  C. Exhaustiveness: Review — dropping Other without splitting Request leaves the same tickets homeless.
  D. Label clarity: Review — "Incident" is the system's word for the record, and the audience includes the people logging the ticket.
  E. AI compatibility: Fail — "Incident" versus "Request".
  F. Other projection: High risk — Request remains a residue bucket, so Other is likely to return under that name.

Chad test
  First try: no. Incident, Request, and How-to Question compete for the same ticket.
  Hesitation: "Incident" versus "Request", and "Request" versus "How-to Question".
  Jargon: Incident.
  Scroll: no.

Gaps
  - A ticket that is not clearly broken and not clearly a how-to. Lands in Request, which is Other by another name. Split Request or move to Option A.
  - Access removal versus a new account. Both sit in Access. Widen the label to Access Change if they stay on this option.

## Recommendation

Use Option A on the form. Agents can log it in one glance, and the five labels retire the Incident / Problem / Issue pile-up that is filling Other today. Use Option B when the leadership pack needs the equipment, software, and data split, and accept the extra choice under Something Broke. Use Option C only when the team cannot rename labels this quarter, and treat Request as a known High risk rather than as a clean category.

## Decision note

# Taxonomy decision — Category

**Status.** Proposed

**Field name.** Category, taken from the brief.

**Domain.** Category on a ServiceNow incident form for a manufacturing helpdesk. The values are types of demand, not the incident's state. The desk's boundary (IT only, or the wider plant floor) is not confirmed.

**Recommendation.** Use Option A. It gives agents five plain labels and retires the synonym pile-up that coincides with Other at about a quarter of tickets. Use Option B when the leadership report needs the equipment, software, and data split. Use Option C only when the team cannot rename labels this quarter.

**Considered**

- **Option A — flat, 5 values.** Agents log the ticket in one glance. The leadership report cannot split equipment from software. Recommended, because it removes the synonym pile-up without adding a second choice.
- **Option B — nested, 4 values.** Leadership can split equipment, software, and data. The caller must pick a child, and a data fix is filed as breakage. Not recommended unless that report is the point of the change.
- **Option C — flat, 5 values.** Lower disruption when labels cannot change this quarter. Incident, Request, and How-to Question still overlap. Not recommended. It keeps the residue that Diagnose was opened to find.

**Resolved in design**

- **Overlaps consolidated.** Incident, Problem, and Issue become Something Broke. Question and How-to become How-to Question.
- **Gaps filled.** Access Change covers grant, change, and removal. Data Fix and Scheduled Change give homes to the two requests that were hiding in Request and Other.
- **Gaps left open.** Safety and facilities, if this desk covers the plant floor, and callers who are not sure the thing is broken. Nobody has accepted that residue yet.
- **Labels rewritten.** System words (Incident, Problem, Issue) become the caller's intent. Other is dropped as a designed value.

**Checklist for the chosen option**

- A. Option count: Pass
- B. Mutual exclusivity: Review — "Something Broke" versus "How-to Question", and "Data Fix" versus "Something Broke"
- C. Exhaustiveness: Review — safety and facilities have no home until the desk's scope is confirmed
- D. Label clarity: Pass
- E. AI compatibility: Review — "Something Broke" versus "How-to Question"
- F. Other projection: At risk — safety, facilities, and unsure-if-broken tickets still land in Other

**Chad test.** First try yes for the five common cases. Hesitation on Something Broke versus How-to Question, and on Data Fix versus Something Broke. No jargon. No scroll.

**Control.** Eight incoming values means the field may be doing too much. Option A brings the top level to five, which fits a dropdown. This field is a classification. Incident state stays a separate field.

**Defaults used.** Hierarchy either, Audience both, AI use unsure, Maturity new.

**Exhaustiveness confirmation.** Still open. Confirm whether this desk covers plant-floor safety and facilities, or IT only. The option is not accepted yet.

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
| Incident | Something Broke | renamed |
| Problem | Something Broke | merged |
| Issue | Something Broke | merged |
| Request | Scheduled Change; Data Fix; Access Change | split |
| Question | How-to Question | merged |
| How-to | How-to Question | renamed |
| Access | Access Change | renamed |
| Other | — | dropped |
