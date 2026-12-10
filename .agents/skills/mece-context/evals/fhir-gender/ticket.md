# Change request

## Summary

Map registration sex literals to FHIR administrative gender.

## Description

Clinic, v2, and HR files use different literals. The attachment is the crosswalk. Nonbinary detail is not in this value set. The author of this request does not deploy it.

## Business justification

Downstream reporting needs the four-code value set, and a model should not invent a fifth code.

## Affected tables

The registration form sex field and the patient administrative-gender column in the source clinical system. No warehouse table.

## Mapping attachment

crosswalk.csv in this package. Do not retype the mapping.

## Acceptance criteria

Coverage is 100 percent of the observed literals, non-blank ids are unique, UNMAPPED is present and active, and the source data owner has accepted the list.

## Rollback

The source owner restores the previous values from the backup taken before the change. The source data owner decides.
