# Second Riksarkivet sample, 16 December 2026

We examined 15 more [MPO records](https://zenodo.org/records/24537476) and found high-confidence passage matches for 13. Six were targeted follow-ups to the [pilot](../mpo-pilot/README.md). The other nine were selected for legibility and promising catalogue descriptions, including biblical commentaries. Seven of those nine matched. These are selected records, so the proportions do not estimate a catalogue-wide success rate.

All six records assigned to Codex 715 now have separate comparisons with William of Auvergne. Five of sixteen in Codex 219 have comparisons with Peter of Herentals. Shared codex numbers guided selection. Each positive result required a passage on the record itself.

The nine fresh selections had no known codex in common with the earlier sample. Two returned to works or witnesses represented in the pilot, Ludolph and the Pauline commentary in Alençon 97. One record (MPO 2118) preserves two distinct papal texts. The [ledger](../../data/mpo.json) counts each MPO number once. Its cumulative totals after this sample are 27 matches and 13 open records.

## First readings

We surveyed 60 images. A separate AI reader for each packet received five numbered images without shelfmarks, catalogue titles or proposed answers. Each image is one complete photograph converted to PNG. The accompanying JSON gives the source, rotation, dimensions and SHA-256 values for the photograph and reader input. The Markdown files preserve the original responses, errors included. They were committed before running the batch corpus search. The files alone cannot certify reader isolation.

- [iris readings](iris.md) · [inputs](iris.json) · MPO 1453, 1530, 1531, 1548, 9573
- [jade readings](jade.md) · [inputs](jade.json) · MPO 11559, 11588, 11553, 11748, 11563
- [lake readings](lake.md) · [inputs](lake.json) · MPO 2995, 1183, 2118, 3036, 5195

The reports quote the first readings. Text recovered from comparisons, including checks on additional sides, is source-assisted. The second text of MPO 2118 was identified from the catalogue quotations and verified on Bilder 3–4. There is no independent first reading of those two sides. No human palaeographic review has taken place.

## Checks and limits

A CoMMA search across 32,763 digitisations used passages from all fifteen readings. It located especially useful witnesses for MPO 3036 and 11588. We compared the photographs with manuscript pages or editions linked from the reports. The catalogue’s descriptions, cross-references and earlier exclusions informed the comparisons. Searches by number, host, text and author were selective. The catalogue has no literature entry for these records, which does not establish that the identifications are new.

- **[MPO 2995](https://sok.riksarkivet.se/bildvisning/R1002995)** (lake 1), Sirach 40. [Hugh](https://gloss-e.irht.cnrs.fr/php/editions_chapitre.php?chapitre=32_40&id=hug&numLivre=32) and [Lyra](https://gloss-e.irht.cnrs.fr/php/editions_chapitre.php?chapitre=32_40&id=lyr&numLivre=32) both discuss anxiety about imagined evils. Neither gives this sequence of Job 17, Wisdom 17 and the Seneca quotation on exaggerating or inventing pain. The machine reading of Caen 6 G 54 follows Lyra here. A useful next check is the distinction between spiritual and bodily suffering on the same side, or the material on Sirach 42 in the other leaf.
- **[MPO 5195](https://sok.riksarkivet.se/bildvisning/R1005195)** (lake 5), Revelation 17. The five divisions around the beast, heads, horns, waters and woman are a better test than the biblical lemmata. [Hugh](https://gloss-e.irht.cnrs.fr/php/editions_chapitre.php?chapitre=83_17&id=hug&numLivre=83) uses a different division. The machine readings of Arras 452 and Reims 127 agree on the rejected kings and their kingdoms, then pass directly to the devil’s former dominion without the five divisions. Check the continuation from MPO 11581 at Revelation 14 before proposing an author.
