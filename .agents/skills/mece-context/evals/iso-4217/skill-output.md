# ISO 4217 currency sample

Path: upstream
Layer: upstream. Not loaded into a vault, a medallion, a data product, or a warehouse. The change request goes to the source owner.
Id style: short code, because ISO 4217 alphabetic codes are already the stable public identifier.
Coverage: 21/21

Rubric
Mutual exclusivity: Pass
Exhaustiveness: Pass
One dimension: Pass
Stable ids: Pass
Label clarity: Pass

Alphabetic codes are preserved, including the no-currency code, which is a real ISO 4217 code and is not the residue. The bare dollar sign and the word pound stay on the residue because each names more than one currency. BTC stays on the residue. This package is a change request. It does not load a table.
