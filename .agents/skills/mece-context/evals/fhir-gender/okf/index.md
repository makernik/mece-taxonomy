---
okf_version: "0.3"
title: "FHIR administrative gender"
description: "Observed registration literals conformed to the four FHIR administrative-gender codes plus the residue."
license: Apache-2.0
---

# Values

* [Male](values/male.md) - Male as recorded for administration. FHIR code male. Not a gender-identity list.
* [Female](values/female.md) - Female as recorded for administration. FHIR code female. Not a gender-identity list.
* [Other](values/other.md) - Administrative other. Gender-identity detail is not in this value set.
* [Unknown](values/unknown.md) - Administrative unknown. A missing literal is not this value.
* [Unmapped](values/unmapped.md) - No target in this list. Do not guess.

# Crosswalk

* [clinic Female](crosswalk/001.md) - exact
* [clinic Male](crosswalk/002.md) - exact
* [clinic NB](crosswalk/003.md) - narrower
* [clinic Nonbinary](crosswalk/004.md) - narrower
* [clinic Prefer not to say](crosswalk/005.md) - narrower
* [clinic UNK](crosswalk/006.md) - synonym
* [clinic Unknown](crosswalk/007.md) - exact
* [clinic X](crosswalk/008.md) - narrower
* [hl7v2 A](crosswalk/009.md) - narrower
* [hl7v2 F](crosswalk/010.md) - exact
* [hl7v2 M](crosswalk/011.md) - exact
* [hl7v2 O](crosswalk/012.md) - synonym
* [hl7v2 U](crosswalk/013.md) - exact
* [hr 1](crosswalk/014.md) - synonym
* [hr 2](crosswalk/015.md) - synonym
* [hr N/A](crosswalk/016.md) - unmapped
* [hr (blank)](crosswalk/017.md) - unmapped
