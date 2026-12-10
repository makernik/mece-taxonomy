# SIC to NAICS 2002 sample

Path: business-rules
Layer: business-rules. Business vault, silver or gold, a consumer data product, or a conformed dimension. Physical load is local practice.
Id style: short code, because the Census 2002 NAICS code is the stable id for this vintage.
Coverage: 14/14

Rubric
Mutual exclusivity: Pass
Exhaustiveness: Pass
One dimension: Pass
Stable ids: Pass
Label clarity: Pass

The Census file is one-to-many for SIC 5812 and SIC 5411. Those literals stay on the residue, and the note lists the 2002 candidate codes. SIC 8111 and SIC 3571 are one-to-one. A 2022 code such as 722511 is a different list, not a rewrite of 722110. The rubric passes because every literal has one row and the list does not pretend a split is one code. The crosswalk is not a function. The steward owns any later choice of a primary.

Steward: Industry classification steward. Role only. A person is still required.
