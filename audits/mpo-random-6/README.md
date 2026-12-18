# Final 50 Swedish MPO records, 18 December 2026

We placed passages in **26 of the final 50 records (52%)**. The other 24 have [individual notes](#records-without-a-new-report) below. This completes the original screening list of 450 non-liturgical records with photographs.

## Coverage of the original list

| Records | Checked | New reports | Without a new report |
| --- | ---: | ---: | ---: |
| Earlier selections from the list | 138 | 101 | 37 |
| [First draw](../mpo-random/README.md) | 50 | 35 | 15 |
| [Second draw](../mpo-random-2/README.md) | 50 | 31 | 19 |
| [Third draw](../mpo-random-3/README.md) | 58 | 29 | 29 |
| [Fourth draw](../mpo-random-4/README.md) | 50 | 32 | 18 |
| [Fifth draw](../mpo-random-5/README.md) | 50 | 29 | 21 |
| Final draw | 50 | 26 | 24 |
| [Additional catalogue checks](../mpo-50b/README.md#additional-catalogue-checks) | 4 | 0 | 4 |
| **Total** | **450** | **283** | **167** |

The six draws cover all [308 records that remained after the earlier selections and checks](../mpo-random-draw.json), with 182 matches. The earlier searches favoured related leaves. Counts refer to MPO numbers. Several numbers can belong to one book, and some catalogue entries already name the work. This sample cannot estimate the proportion of the entire Swedish collection that can be identified.

The [MPO ledger](../../data/mpo.json) includes two further reports outside the screening list (8827 and 9033). The four checks on Peter the Chanter (16, 7601, 8786 and 8787) are recorded separately. That gives 285 published reports and 163 records without a new report in 448 ledger entries. The latter include records where earlier scholarship already identifies the text.

## Sampling

We removed the fifth draw from its list of 100 and committed [the remaining 50 and their order](../mpo-random-6-draw.json) before inspecting the photographs. Every remaining ID was included. For the reading order we joined the full main commit after PR #128, a colon and the decimal MPO number without leading zeros, then sorted by the SHA-256 digest of the UTF-8 string. There were no substitutions.

Twenty-seven records have a codex number in [MPO v1.1](https://zenodo.org/records/24537476), representing 21 groups. Eighteen records belong to groups sampled before. The other 23 records lack a codex number. Each piece needs evidence of its own.

## Photographs and readings

MPO 11491 is paper and the other 49 are parchment. We surveyed 170 images from the 50 manifests (165 distinct files by hash) at reduced size and chose a photograph for each record. Seven isolated AI first readers received numbered PNGs without catalogue descriptions or suggested identifications. The lists below give source links, rotations, dimensions and file hashes. The unedited readings retain uncertain expansions, gaps and errors. We committed them before searching.

- [Alder](alder.md) and [photographs](alder.json)
- [Elm](elm.md) and [photographs](elm.json)
- [Pine](pine.md) and [photographs](pine.json)
- [Holly](holly.md) and [photographs](holly.json)
- [Oak](oak.md) and [photographs](oak.json)
- [Yew](yew.md) and [photographs](yew.json)
- [Walnut](walnut.md) and [photographs](walnut.json)

## Comparisons

Of the 26 reports, 25 show excerpts read with the comparison text. The report for MPO 140 quotes its image-only reading. Each report links back to its original reading.

We searched [CoMMA](../../tools/COMMA.md), a corpus of 32,763 digitised manuscripts, for parallels to the first readings in Latin script. We checked Church Slavonic texts against their own sources. The individual reports link the evidence used for comparison. The [catalogue](https://zenodo.org/records/24537476) sometimes names the work but leaves a sermon, commentary or second leaf unidentified. We counted a passage only when its wording and sequence resolved an open question. A quotation by itself, a passage MPO already places or an identification already in the literature contributes no new match.

For MPO 138, 4340, 9164, 11485 and 11579, the decisive passage was on a different photograph from the first reading. The reports distinguish the source-assisted comparison from the unedited first reading.

### What the comparisons add

- MPO already associates [11659](../../fragments/MPO-11659/README.md) and [11660](../../fragments/MPO-11660/README.md) as pieces of one leaf. Both preserve Nicholas of Lyra’s postil on 1 Peter. The repetition of *fratrem suum* helps explain a jump in the text.
- The catalogue assigns [9614](../../fragments/MPO-9614/README.md) to Innocent IV. Both sides of this strip follow Bernard of Parma’s ordinary gloss on the Decretals. That correction applies only to the strip.
- The match on [4340](../../fragments/MPO-4340/README.md) concerns a five-line marginal gloss on Leviticus 25:24. A Paris commentary attributed to Stephen Langton has the same explanation about Cain and Adam. The writer of the marginal note is unknown.
- The *Prolog* is already known at [11387](../../fragments/MPO-11387/README.md). The report places individual entries in April. We could check the inventory in *Cyrillica Suecana* but could not consult Steensland’s own description of no. 43, so earlier identification of those entries remains possible.

### Independent review

Claude Fable 5.2 read manuscript crops separately before comparing the proposed reports with the manuscript and source evidence. We removed the proposed passage for MPO 7723, limited the perjury comparison on 4233 to the rubric, and distinguished catalogue attributions from text matches. Several dates in the Slavonic reports come from comparison copies. The counts were checked against the draw and the ledger results. This was an AI review of selected passages. Human palaeographic review and priority remain outstanding.

## Records without a new report

- **[MPO 75](https://sok.riksarkivet.se/bildvisning/R1000075)** ([elm 6](elm.md#6)). On Bild 2 the sideways strip has a possible cross-reference beginning sup. de at the foot of a column, but the words that follow are unclear. The strip’s reported heading De maioritate et obedientia belongs to VI 1.17, Episcopali sede vacante (Friedberg II, col. 990), immediately after the catalogue’s tentative VI 1.16, De officio ordinarii. Comparison with the gloss of Johannes Andreae and the commentaries of Guido de Baisio and Johannes Andreae yielded no connected match on either piece, so a sharper image of the strip’s last lines is needed to identify the citation and test the surrounding prose.

- **[MPO 3119](https://sok.riksarkivet.se/bildvisning/R1003119)** ([alder 7](alder.md#7)). Turn Bild 2 a quarter turn counterclockwise to see the short line beginnings beside the stitches at the top of the Ezekiel leaf, including a possible mul… and a red initial spanning two lines. Neither comparison with the Psalter in the same account volume (MPO 3118) nor the 1959 microfilm of Närkes handlingar 1592:19 (frames 92–93) yielded connected wording for the strip. A close photograph along the overlap beside the red initial could show whether more letters survive under the seam.

- **[MPO 3568](https://sok.riksarkivet.se/bildvisning/R1003568)** ([oak 1](oak.md#1)). On Bild 2, right column, the notes on royal seals and on a church judge imposing punishment without mortal sin follow one another as in John of God’s Casus, Vatican, Pal. lat. 645, f. 168ra, at X 5.20.3. Bild 4, left column, also shares notes on judicial duty and prayers of princes with f. 175ra at X 5.33.17, but the cases are worded differently and some notes also occur in Bernard of Parma. To identify this collection, compare a further witness that combines the same notes with Stockholm’s short question about executing a sentence based on forged letters at X 5.20.2.

- **[MPO 3924](https://sok.riksarkivet.se/bildvisning/R1003924)** ([pine 7](pine.md#7)). The top of Bild 1 appears to cite Gregory’s Moralia and a fifth question with an incipit beginning Hum…, possibly Gratian C.22 q.5 c.11 on words and intention. The lower red N introduces Neque furios…, also found in Gratian C.32 q.7 c.26 on capacity to marry, but neither the search in Bernard of Parma’s gloss nor comparison with Raymond of Peñafort’s marriage treatise recovered the intervening argument. The next test is to find the red-underlined Non esse… immediately before Neque furiosus in a gloss on matrimonial consent.

- **[MPO 4298](https://sok.riksarkivet.se/bildvisning/R1004298)** ([alder 3](alder.md#3)). On Bild 1 the damaged line above the red and blue paragraph marks may contain per eandem sanitatem. Searches for that phrase and comparison with the discussion of health in Galen’s Tegni and the opening of Averroes’ Colliget yielded no matching sequence across the paragraph breaks. A sharper image of the two lines after the blue mark could establish what the writer says about the art and provide a more distinctive search phrase.

- **[MPO 5253](https://sok.riksarkivet.se/bildvisning/R1005253)** ([walnut 5](walnut.md#5)). On Bild 2, a possible transuersali and an abbreviated gradu above the kinship examples quoted by MPO suggest a calculation of collateral degrees. A search for fratrum distat with a nepote led to John of San Gimignano’s Advent sermons, where the examples occur in reverse order, while Aquinas on Sentences IV, distinction 40, moves from the two brothers to a general rule. A wider view at the sewing could show whose nephew or grandson is meant and allow the example to be checked against a specific commentary.

- **[MPO 5272](https://sok.riksarkivet.se/bildvisning/R1005272)** ([yew 6](yew.md#6)). Bild 3, right column, introduces Titius and Seius in Praeterea (X 2.8.2) and allows time to find an advocate. In Litterae tuae the rent appears to be overdue for two years and more, where Bernard of Parma’s Casus longi in Madrid I/102, image 66, and the anonymous MPO 1655, Bild 1, give three. The ordinary gloss also discusses finding an advocate, so identifying the commentary requires another copy that combines the named litigants and the intervening notes with this version of the rent case.

- **[MPO 5736](https://sok.riksarkivet.se/bildvisning/R1005736)** ([walnut 8](walnut.md#8)). On Bild 3 the left column condenses Richard of Middleton’s commentary on the Sentences IV.39, from the Canaanites and Esther’s marriage to Ahasuerus to the need for baptism even if one believes every article of faith. On Bild 4 the right column combines wording found in Henry of Gorkum’s Conclusiones IV.42 about a spouse acting to force a separation with Richard’s objection that spiritual kinship conflicts with none of the goods of marriage. A witness with the same cuts and transition would be needed to identify the compilation.

- **[MPO 6128](https://sok.riksarkivet.se/bildvisning/R1006128)** ([oak 6](oak.md#6)). On Bild 2, read upside down relative to the photograph, a reply in the left column appears to ask whether the concept of a human differs in species from its object. We could not trace the sequence of replies in the questions on universals edited by Pinborg for Radulphus Brito or by [Marmo for Hytpibbius, Appendix B](https://cimagl.saxo.ku.dk/download/87/87marmo180-266.pdf#page=51). A clearer image of the lines following conceptus hominis would help test whether the argument about predication leads to an infinite regress.

- **[MPO 6156](https://sok.riksarkivet.se/bildvisning/R1006156)** ([elm 3](elm.md#3)). On Bild 1, low in the right column between the blue and red paragraph marks, the damaged lines appear to read Platonis, separata, part of subsist- and then singularia. The issue may be whether universals subsist apart from individuals. Neither Radulphus Brito’s questions on Porphyry (q. 6) nor John of Jandun’s questions on the soul (I, q. 8) yielded the sequence of arguments, so the next check is the passage on universals in Peter of Auvergne’s questions on Porphyry in Basel, Universitätsbibliothek, F III 20, ff. 109ra–113vb.

- **[MPO 7214](https://sok.riksarkivet.se/bildvisning/R1007214)** ([alder 5](alder.md#5)). On Bild 2, lower right below the decorated O, the definition beginning Hereticus est qui alicuius temporalis commodi leads into the derivation of heresy from choice, reversing the order of Gratian, C.24 q.3 cc.27–28. These are embedded sources, and neither Astesanus nor Durand’s Speculum reproduces the transition from title VII to VIII. A further test would be to look for the sequence of the suspended schoolmaster, absolution of penitents and baptism in the left column of Bild 2 in other copies of the same numbered titles.

- **[MPO 7723](https://sok.riksarkivet.se/bildvisning/R1007723)** ([yew 4](yew.md#4)). MPO names Peter of Auvergne’s continuation of the commentary on the Politics. The left column of the only photograph, marked II, probably corresponds to book IV, lecture 11, paragraphs 17–19 in the Turin text. A possible crescentibus and the next Deinde cum dicit lie about seven lines apart, but the surface is too abraded to confirm the intervening argument. A clearer view of the second underlined lemma and the following words about ancient republics could test this placement.

- **[MPO 8064](https://sok.riksarkivet.se/bildvisning/R1008064)** ([yew 3](yew.md#3)). In the small upright note at the foot of Bild 2, de eo quod fit appears to recur, with a possible reference to repletion in the last line. The discussion of generation in Aristotle’s Metaphysics VII and the contrast between fullness and evacuation in Hippocrates’ Aphorisms VI.39 gave no connected match to the note. A clearer view of the erased lines immediately above it is needed to link the note to the main text, since the large inverted script belongs to the adjoining missal.

- **[MPO 8628](https://sok.riksarkivet.se/bildvisning/R1008628)** ([elm 2](elm.md#2)). On Bild 1 (Ir, lower right), the objection that knowledge does not come with ordination and the example of a judge who lacks legal knowledge parallel Aquinas, Scriptum IV, d. 18, q. 1, a. 1, qc. 3, argument 2 and reply. Below the Holcot citation on Bild 4 (IIv, lower right), the sequence from suggestion through consent and action, James 1 and the case of delight short of consent closely follows Bonaventure, Breviloquium III.8, with mortal sin in place of actual sin at the start. Searches for the intervening definition of sin as a disorder of the will did not place the compilation, so the next test is a witness that joins the objection about venial sin and pleasure to the Bonaventure passage in that order.

- **[MPO 8956](https://sok.riksarkivet.se/bildvisning/R1008956)** ([yew 7](yew.md#7)). Bild 1 shows sewing holes along the left edge and Bild 2 shows thread and narrow slivers of material at the right joint. Neither exposes a readable line on the four reported guards, and the only two images show the known Luke faces, 1r and 2v. The Riksarkivet entry for Länsregister 1, item 1.4, offers no further scan, so the next step is photography of the opened joint and separate views of the erased 1v and 2r under multispectral light.

- **[MPO 9176](https://sok.riksarkivet.se/bildvisning/R1009176)** ([oak 5](oak.md#5)). On Bild 2 the left column retells the prison release and the officers’ report in Acts 5, which the 1576 Pseudo-Abdias skips between the healings and Samaria. In the right column the Samaritans speak in different tongues and Simon offers Peter money to confer that same ability. Vincent of Beauvais passes from the release to teaching in the temple without the officers’ report (Speculum historiale VII.69). The Historia scholastica mentions tongues at the first point only. A life of Peter with both the prison narrative and this double reference to tongues would help identify the text.

- **[MPO 9428](https://sok.riksarkivet.se/bildvisning/R1009428)** ([elm 7](elm.md#7)). Bild 1 concerns prayer as penance despite MPO’s grammar label. Comparison with Thomas Aquinas, Scriptum super Sententiis IV, d. 15, q. 4, places the four reasons for praying aloud in the left column at a. 2, qc. 1 and the distinction between meriting and obtaining a request on the right at a. 7, qc. 3. The leaf joins these as questions eight and nine and skips the second objection in the latter, so identifying the compilation requires a witness with the same numbering, transition and omissions.

- **[MPO 9839](https://sok.riksarkivet.se/bildvisning/R1009839)** ([holly 2](holly.md#2)). In Bild 1 the red abbreviations off, secr and what looks like co down the right side suggest the offertory, secret and communion of a Mass. Square notes and four-line staves cross darker lettering, some of which reads more clearly in reflection, and a search of GregoBase melodies gave no secure match. Multispectral imaging below the fold could separate the prayer by the red S from possible offset text and recover the communion incipit.

- **[MPO 10286](https://sok.riksarkivet.se/bildvisning/R1010286)** ([elm 1](elm.md#1)). Below the passage quoted by MPO, Bild 1 turns from anointing Jesus to being anointed by him and links humility with the ointment. On Bild 2 the warning against leaping upwards leads from Lucifer’s fall and Adam’s exile through Cain and the Babylonians to Nebuchadnezzar and Herod. Bernard of Clairvaux’s Sermones super Cantica 75.8 makes a similar reversal but continues with the women announcing the Resurrection, so the next test is to look for “vides luciferi casum” with “deiectionem Nabugodonosor” in manuscript sermon collections independently of Bild 1.

- **[MPO 10515](https://sok.riksarkivet.se/bildvisning/R1010515)** ([elm 5](elm.md#5)). The words beside the left fold on Bild 1 (primiti… and …dotem) fit Leviticus 23:10 on leaf I, and the writing up to the right fold on Bild 2 follows Leviticus 23:36–39. Enlarging both edges yielded no connected words assignable to leaf II. Of the two copies of the 1617 Estland land register listed under Bihang II:8, locate the booklet with this cover and have a conservator photograph the inside of the folded guard.

- **[MPO 10642](https://sok.riksarkivet.se/bildvisning/R1010642)** ([alder 1](alder.md#1)). On Bild 3 the lecturer contrasts three elements of a pleading with Hugh of Besançon’s two, fact and law, then asks what happens if only the grounds of the claim are denied. Bertram already quotes the distinction (Kanonisten und ihre Texte, p. 141 n. 13) and places both leaves at X 2.4.1–2.6.1 (p. 139). Hostiensis and John Andreae both parallel the competing definitions of joinder on Bild 2, so naming the lecturer requires an attributed copy that also preserves the question following Hugh’s opinion.

- **[MPO 11217](https://sok.riksarkivet.se/bildvisning/R1011217)** ([pine 3](pine.md#3)). On Bild 3 the left column runs from an ass begetting someone to whether a truth must be necessary and then, across the column break, to a lecturer in Paris and an ass. Peter of Spain’s Syncategoreumata VIII–IX has these examples separately in a different order, and Ockham’s Summa logicae III–4, chapter 8 treats composition and division together where Bilder 3 and 4 have separate initials. A witness should reproduce the three examples together under amphiboly, while the discussion of the phantasm and the possible intellect on Bild 2 needs a separate comparison.

- **[MPO 11430](https://sok.riksarkivet.se/bildvisning/R1011430)** ([elm 4](elm.md#4)). On Bild 2 three decorated S initials stand about eleven lines and then two lines apart, with a blue paragraph mark beside the second initial. The proposed Rosarium has several runs of S openings, including those at Distinction 30 (Venice 1495, scan 79), but the surviving words between initials did not establish a match. A multispectral image of the two lines beside the blue S could recover the short passage needed to distinguish these sequences.

- **[MPO 11576](https://sok.riksarkivet.se/bildvisning/R1011576)** ([pine 2](pine.md#2)). The lower part of Bild 1 follows the Glossa ordinaria on 1 Samuel 26, 28, 30 and 31, from sleep as hardness of heart through Saul and the medium to the weak who share the reward and Saul’s sword. On Bild 2, beside De falsa humilitate and below it, the compiler puts the man of blood barred from building the temple before the warning to those who correct others, reversing their order in the Rusch gloss on 2 Samuel 7. A second florilegium with that order and those rubrics would help identify the collection itself.
