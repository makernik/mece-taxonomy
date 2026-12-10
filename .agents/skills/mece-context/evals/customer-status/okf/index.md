---
okf_version: "0.3"
title: "Synthetic customer status"
description: "A labelled synthetic CRM and ERP status extract conformed to one commercial-status list."
license: Apache-2.0
---

# Values

* [Prospect](values/prospect.md) - A party that has not placed an order.
* [Active](values/active.md) - A party we currently sell to.
* [On hold](values/on-hold.md) - The commercial relationship is paused and expected to resume.
* [Closed](values/closed.md) - The commercial relationship has ended.
* [Inactive](values/inactive.md) - Retired id. Use closed. Do not reuse this id.
* [Unmapped](values/unmapped.md) - No target in this list. Do not guess.

# Crosswalk

* [crm Customer](crosswalk/001.md) - synonym
* [crm Do Not Contact](crosswalk/002.md) - unmapped
* [crm Former Customer](crosswalk/003.md) - synonym
* [crm Inactive](crosswalk/004.md) - one-to-many
* [crm Lead](crosswalk/005.md) - many-to-one
* [crm Prospect](crosswalk/006.md) - exact
* [crm (blank)](crosswalk/007.md) - unmapped
* [erp 01](crosswalk/008.md) - synonym
* [erp 02](crosswalk/009.md) - synonym
* [erp 99](crosswalk/010.md) - unmapped
* [erp Active](crosswalk/011.md) - exact
* [erp Blocked](crosswalk/012.md) - unmapped
* [erp Closed](crosswalk/013.md) - exact
* [erp On Hold](crosswalk/014.md) - synonym
