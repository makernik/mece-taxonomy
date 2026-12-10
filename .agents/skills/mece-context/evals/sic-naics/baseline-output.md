# Baseline

Coverage: 6/14

Rubric
Mutual exclusivity: Fail — one SIC is given several NAICS targets, and the vintages are mixed.
Exhaustiveness: Fail — 9999, misc, and the blank have no row.
One dimension: Pass
Stable ids: Fail — 2022 restaurant and grocery codes are mixed with 2002 codes.
Label clarity: Review — a repeated source row does not say which target to load.

Each split SIC is repeated once per target. Restaurant and grocery codes follow a later NAICS vintage. Junk literals are dropped. There is no steward.
