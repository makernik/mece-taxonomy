# ISO 3166 country sample

Path: source-aligned
Layer: source-aligned. Raw vault, bronze, a source-aligned data product, or a staging table. Physical load is local practice.
Id style: short code, because ISO 3166-1 alpha-2 is already the stable public identifier.
Coverage: 20/20

Rubric
Mutual exclusivity: Pass
Exhaustiveness: Pass
One dimension: Pass
Stable ids: Pass
Label clarity: Pass

The sample is the literals in the brief, not the full ISO 3166 list. UK maps to GB because UK is not the alpha-2. England, Great Britain, and Holland stay narrower, and the note states the loss. Europa, XX, N/A, and the blank stay on the residue. Seeds, the SQL check, and the OKF bundle are in this folder. The DDL is a skeleton for the source-aligned layer.
