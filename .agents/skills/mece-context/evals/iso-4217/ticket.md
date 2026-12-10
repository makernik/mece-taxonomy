# Change request

## Summary

Adopt ISO 4217 alphabetic codes on the ledger currency field.

## Description

The ledger stores symbols, numeric codes, and local stand-ins beside alphabetic codes. The attachment maps each observed literal. The author of this request does not deploy it.

## Business justification

A finance report and a context layer need one currency id. A bare dollar sign is ambiguous and a model will misread it.

## Affected tables

The source ledger currency-code table and the document currency column. No warehouse table.

## Mapping attachment

crosswalk.csv in this package. Do not retype the mapping.

## Acceptance criteria

Coverage is 100 percent of the observed literals, non-blank ids are unique, UNMAPPED is present and active, and the source data owner has accepted the list.

## Rollback

The source owner restores the previous values from the backup taken before the change. The source data owner decides.
