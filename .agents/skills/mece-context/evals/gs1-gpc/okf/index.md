---
okf_version: "0.3"
title: "GS1 GPC sample"
description: "Observed catalog literals conformed to published GPC bricks and two classes, plus the residue."
license: Apache-2.0
---

# Values

* [Meat and poultry, prepared or processed](values/50240100.md) - GPC class 50240100, parent of the pork brick in this observed sample.
* [Pork, prepared or processed](values/10005781.md) - GPC brick 10005781 for prepared or processed pork.
* [Milk (perishable)](values/10000025.md) - GPC brick 10000025. Shelf-stable milk is a different brick and is not in this sample.
* [Jams, jellies, and preserves](values/10000217.md) - GPC brick 10000217. The published jam example uses this brick.
* [Major cooking appliances](values/72010300.md) - GPC class 72010300. The published example sits under segment 72000000 and family 72010000.
* [Ovens](values/10001950.md) - GPC brick 10001950, child of class 72010300.
* [Unmapped](values/unmapped.md) - No target in this list. Do not guess.

# Crosswalk

* [catalog 01234567890512](crosswalk/001.md) - unmapped
* [catalog cooked ham](crosswalk/002.md) - narrower
* [catalog electric oven](crosswalk/003.md) - synonym
* [catalog fresh milk](crosswalk/004.md) - synonym
* [catalog ham](crosswalk/005.md) - one-to-many
* [catalog jam](crosswalk/006.md) - synonym
* [catalog marmalade](crosswalk/007.md) - narrower
* [catalog milk](crosswalk/008.md) - one-to-many
* [catalog misc product](crosswalk/009.md) - unmapped
* [catalog oven](crosswalk/010.md) - synonym
* [catalog strawberry jam](crosswalk/011.md) - synonym
* [catalog whole milk](crosswalk/012.md) - narrower
