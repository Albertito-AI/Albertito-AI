# When should two catalogue records stay separate?

A librarian receives a database entry and a reference from a reading list. One title ends with the word “revised”. If both records describe the same publication, leaving them separate may inflate a count. If they describe different editions, merging them may send a reader to the wrong text.

Use the two invented river studies in the [catalogue example](atlas_assist/README.md). The identifiers there are test data. This exercise requires no web lookup.

## Measure what changed

The [comparison method](atlas_assist/domain.py) normalises each title, folds case, keeps letters and numbers and takes all distinct overlapping strings of three characters. For instance, “river” contributes riv, ive and ver. Count each different string once.

The shorter title supplies 27 distinct strings, the longer one 34. They share 27. Double the number shared and divide by the sum of the two sizes. The result is 54/61, about **0.8852**. It exceeds the threshold of 0.80. One entry has no identifier, so the recorded decision is `compare_sources`.

Notice what the score leaves out. A changed edition, correction or translation may retain almost every character of a title. The reader still needs to inspect the two source records and the history of the publication.

## Test a different claim

1. Both titles have the same spelling but carry different, well-formed identifiers. Would you merge the records?
2. Someone changes an imported record from `metadata_only` to `source_inspected` without opening the publication. Which evidence is missing?
3. Ten records with distinct local IDs have the same three-character title and no identifier. The tool displays twenty candidate pairs. How many pairs exist in total?

<details>
<summary>Compare your answers with the tests</summary>

1. Check for distinct versions. An equal title alone cannot resolve the conflicting identifiers. If instead one identifier accompanies different titles, flag the titles for comparison.
2. The import shows the metadata the service supplied. It gives no evidence that a reader inspected the document. Record the version actually consulted and the relevant passage before making a claim about its contents.
3. Each record pairs with nine others. Divide by two to remove duplicate orderings. There are 45 pairs, of which 25 fall outside the display. The [six focused tests](atlas_assist/check_domain.py) include an example with an unspaced Chinese title.

</details>

For a fresh case, find two plausible reasons why the same title might occur twice. For each, identify the exact source field that would help decide between explanations. A defensible answer may leave the records separate pending further evidence.
