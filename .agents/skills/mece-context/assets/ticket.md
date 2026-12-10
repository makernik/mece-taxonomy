# Change request

## Summary

One line a queue can scan. Name the list and the source system.

## Description

What is wrong with the source values, and the controlled list you want the source to hold. The author of this request does not deploy it.

## Business justification

Why the source owner should spend the change. Include the reporting or AI-context use, and the cost of leaving synonyms in the source.

## Affected tables

Source-system tables and columns only. Do not name a warehouse table here.

## Mapping attachment

The crosswalk seed. Do not paste a second mapping that disagrees with it.

## Acceptance criteria

Coverage is 100 percent of the observed literals, non-blank ids are unique, `UNMAPPED` is present and active, and the source data owner has accepted the list.

## Rollback

How the source owner puts the previous values back, and who decides to do that.
