# FHIR administrative gender

Path: upstream
Layer: upstream. Not loaded into a vault, a medallion, a data product, or a warehouse. The change request goes to the source owner.
Id style: short code, because the FHIR administrative-gender code is already the stable public identifier.
Coverage: 17/17

Rubric
Mutual exclusivity: Pass
Exhaustiveness: Pass
One dimension: Pass
Stable ids: Pass
Label clarity: Pass

The value set has four codes. Nonbinary, X, NB, and v2 Ambiguous are narrower than other, and the note says the detail is dropped. Prefer not to say is narrower than unknown. N/A and a blank are not unknown. The source owner applies the change. This run does not edit a clinical system. The workshop agenda is in this folder.
