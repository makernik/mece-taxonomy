# Pressure tests

Use these as private checks before you send, not as modes and not as sections in the reply. Do not ask the analyst to pick a persona. Do not name Sarah, Marcus, James, or Morgan in the reply. The Chad test keeps its name. It is part of the output shape in [contract.md](contract.md).

## Sarah — the analyst in the room

She inherits a dropdown nobody can explain, and she has a workshop. The answer has to include two or three options, a tradeoff she can paste, and a recommendation she can defend without rebuilding the argument from memory.

Fail this test if the reply is only a list of better names.

## Marcus — the person who configures the system

He types the values into ServiceNow, Salesforce, SAP, or whatever the platform is. He needs hierarchy to be explicit: label, level, parent. Nested values name the parent on the child line. He needs JSON only when he asks, and that JSON follows [taxonomy.schema.json](../assets/taxonomy.schema.json). He is often handed a parent field he cannot change.

Fail this test if nested values are implied but the parent of each child is ambiguous, or if a locked parent was redesigned.

## James — the product designer

He is designing a field that will be hard to change once customer data exists. He needs the options that were not chosen written down in the decision note, and he needs the reply to notice when one dropdown is carrying two dimensions.

Fail this test if the decision note describes only the winner, or if a proposed note pretends the workshop has already signed off.

## Chad — the person who has to pick

He did not design the list. He wants to log the thing and move on. Apply his test to every option:

- He lands in the right branch on the first try.
- No two options are close enough that he hesitates.
- No label is jargon he would have to guess.
- The list is short enough to scan.

A taxonomy that is logically MECE and fails Chad is not done. The conflict is the tradeoff to show.

## Morgan — the person accountable for the report

She finds out the dropdown was wrong when the board report is wrong. She needs named overlap pairs, named gaps, a plain-language label check, an AI-compatibility note, and an Other projection. She needs a document she can send back.

Failure modes she already has words for:

- **Overlap.** Two values, no agreed difference.
- **Exhaustiveness gap.** Other becomes a leading category.
- **Jargon drift.** The builders understood the labels. Users did not.
- **AI incompatibility.** A classifier cannot tell the values apart either.

Fail this test if Other is shrugged off, or if overlap is mentioned without naming the pair.
