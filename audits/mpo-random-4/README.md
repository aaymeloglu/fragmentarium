# Fourth random sample of 50 Swedish MPO records, 17 December 2026

We placed passages in **32 of 50 records (64.0%)**. The [MPO ledger](../../data/mpo.json) now has 230 published reports from 348 attempts. The four random draws together account for 127 matches in 208 records. The earlier samples included targeted searches for related leaves.

## Sampling

We started with the [third random sample](../mpo-random-3/README.md) and removed its 58 numbers from the 208 eligible records. We committed the [remaining 150 numbers and the new draw](../mpo-random-4-draw.json) before inspecting the photographs. To reproduce the draw, join the seed (the full main commit after PR #126), a colon and the decimal MPO number without leading zeros. Sort the UTF-8 strings by their SHA-256 digests and take the first 50. We made no substitutions. This leaves 100 unscreened records in the original set of 450. That set now has 346 formal attempts and four preliminary checks (16, 7601, 8786 and 8787). The ledger includes two further records outside that set (8827 and 9033).

Twenty-three records have a codex number in [MPO v1.1](https://zenodo.org/records/24537476), representing 22 groups. Nine of those records belong to groups sampled before. The other 27 have no codex number. A result counts once per MPO number, even if several passages match. Each piece needs evidence of its own.

## Photographs and readings

One record, MPO 11509, is on paper. The other 49 are on parchment. The 50 manifests have 170 image entries, with 166 distinct photographs by file hash. We surveyed them at reduced size and chose a photograph for each record. Seven separate AI readers received numbered PNGs without catalogue descriptions or proposed identifications. The following lists give the original URLs, rotations, dimensions and hashes of the photographs, PNGs and unedited readings. We committed the readings before searching. They retain errors and proposed expansions.

- [Birch](birch.md) and [photographs](birch.json)
- [Maple](maple.md) and [photographs](maple.json)
- [Beech](beech.md) and [photographs](beech.json)
- [Larch](larch.md) and [photographs](larch.json)
- [Ash](ash.md) and [photographs](ash.json)
- [Cedar](cedar.md) and [photographs](cedar.json)
- [Willow](willow.md) and [photographs](willow.json)

## Comparisons

We searched [CoMMA](../../tools/COMMA.md), a corpus of 32,763 digitised manuscripts, for parallels to the first readings in Latin script. We checked Church Slavonic texts against their own sources. The individual reports link the evidence used for comparison. The [catalogue](https://zenodo.org/records/24537476) sometimes names the work but leaves a sermon, commentary or second leaf unidentified. We counted a passage only when its wording and sequence resolved an open question. A quotation by itself, a passage MPO already places or an identification already in the literature contributes no new match.

For MPO 483, 1401 and 1518, the decisive passage was on a different photograph from the first reading. The reports distinguish the source-assisted comparison from the unedited first reading.

### A painted letter split between two records

The [MPO 10783 report](../../fragments/MPO-10783/README.md) places the Church Slavonic readings for Lazarus Saturday. The catalogue suggests Isaiah. In the photograph, the reading from Hebrews 13 ends just before a large painted В opens John 11.

The upper photograph below comes from [10783, Bild 2](https://lbiiif.riksarkivet.se/arkis!R1010783_00002/76,504,1000,154/800,/0/default.jpg). The lower one comes from [11394, Bild 2](https://lbiiif.riksarkivet.se/arkis!R1011394_00002/748,110,250,907/,800/270/default.jpg), turned a quarter turn counterclockwise. The archive serves both details at the same display width. Follow the red and blue strokes at the left and the yellow dots along the edge of the letter. The final full line of the upper piece names Mary and Martha and ends with the word for “sister”. The next line completes the phrase and continues with the anointing of Jesus.

![Upper part of the decorated initial on MPO 10783](https://lbiiif.riksarkivet.se/arkis!R1010783_00002/76,504,1000,154/800,/0/default.jpg)<br>
![Lower part of the decorated initial on MPO 11394](https://lbiiif.riksarkivet.se/arkis!R1011394_00002/748,110,250,907/,800/270/default.jpg)

The word split between the pieces is easier to check. On [11394, Bild 1](https://lbiiif.riksarkivet.se/arkis!R1011394_00001/full/max/270/default.jpg) the last line breaks at *озло*. The top line of 10783, Bild 2, continues *[б]лени* in Hebrews 13:3. The photographs differ in scale and colour. We cannot trace the individual strokes across the cut. This comparison supports a join across the cut on this leaf. It does not establish every other edge or the binding history. We counted only 10783. The companion strip already has a catalogue entry for John 11.

### A Swedish play on the reverse

On [MPO 11633, Bild 2](https://lbiiif.riksarkivet.se/arkis!R1011633_00002/full/max/90/default.jpg), a piece of printed paper covers part of the medieval parchment. The catalogue notes the paper. It comes from Andreas Johannis Prytz’s *En Lustigh Comoedia om Konung Gustaf then Första*, [printed in Uppsala in 1622](https://litteraturbanken.se/export/faksimil/lb2519084.pdf#page=10).

The line endings about a claimant to the name of Sture, a burial at Uppsala and plans for a meeting at Västerås follow [Act IV, scene VI](https://litteraturbanken.se/export/faksimil/lb2519084.pdf#page=67). The rhyme *religion* and *opinion* gives way to the heading for scene VII and a conversation between Bishop Brask and a student. At the other end, upside down, the starts of lines match [the next page](https://litteraturbanken.se/export/faksimil/lb2519084.pdf#page=68). These readings use the printed text to interpret the cut lines. We excluded the play from the count because the catalogue question concerns the medieval Latin text.

## Scope and independent review

For [MPO 4880](https://sok.riksarkivet.se/bildvisning/R1004880), the short marginal summary has a parallel in print. The surrounding legal text remains open. We excluded this record as well as the printed play.

We checked catalogue descriptions, related leaves, host volumes and earlier scholarship where available. The reports identify selected passages. They do not establish priority, and no human palaeographer has verified the readings. Some print catalogues and critical editions remained inaccessible. The samples come from a screening list and cannot establish a rate for the entire Swedish collection.

Claude Fable 5.2 read numbered crops without the proposed answers, then examined proposed reports against manuscript images and comparison passages in separate sessions. We checked the columns for the two Ascension sermons on MPO 28384 and the chapter breaks for the *Metaphysics* on MPO 11561 with additional images. We removed uncertain variants, marked the shorter text on MPO 7228 and limited the claim for MPO 1401 to a sewn strip. We retained question 23 on MPO 11458 after checking the additional passage against Paris, Latin 3260, f. 151rb. For MPO 9678 we counted the articles across all 119 questions in the first part of the *Summa theologiae* to test the numbers on the left. The reviewer checked selected passages and the counts. The comparison leaves several author attributions and some marginal notes open.

## Records without a new report

- **[MPO 168](https://sok.riksarkivet.se/bildvisning/R1000168)** ([maple 7](maple.md#7)). On Bild 1, after a half turn, the right column has a short red heading and a possible ‘sedebat in portis’ a few lines below it. The Corpus Corporum hits continue with ‘ecclesiae’, which I cannot read here, and the Internet Archive search for ‘sedebat in portis atrii’ gave no match. A multispectral image of the heading and the first five lines below it could supply a subject or a longer phrase.

- **[MPO 1070](https://sok.riksarkivet.se/bildvisning/R1001070)** ([beech 5](beech.md#5)). The four images show two pairs of matching tears and holes (Bild 1–2 and 3–4), with no separate views identifiable as the two other remnants. Turned through 180 degrees, Bild 3 has possible qui and habebat on successive lines, compatible with Acts 18:18 before the catalogued 18:19, but the intervening words are lost in surface damage and show-through. Comparison with Acts 11 and 18:26–19:2 yielded no secure further passage, so separate photographs of the accompanying pieces and multispectral images around the chapter numeral on Bild 4 would help.

- **[MPO 3146](https://sok.riksarkivet.se/bildvisning/R1003146)** ([beech 2](beech.md#2)). On Bild 4, inopes locupletauit and captiuos liberauit lead into the verse Exulta reuerenda, as in the Wednesday responsory in Paris, BnF, NAL 688, f. 222r. The seam and the close-up in MPO 3145, Bild 3, place these words on the adjoining Cantus sororum strip. None of the five views yielded continuous text on the large two-column leaf itself, where a multispectral image of the right column in Bild 2 could recover the faded final lines.

- **[MPO 4880](https://sok.riksarkivet.se/bildvisning/R1004880)** ([maple 2](maple.md#2)). In Bild 3 the small block headed *Cum dilect…* distinguishes a defence from a claim for restitution. Both branches and the ending *ea probata restituetur* match the summary above [X 2.10.2 in the Rome edition, col. 601](https://iiif.library.ucla.edu/iiif/2/ark%3A%2F21198%2Fzz001762gh/full/2300,/0/default.jpg). The first reading follows the attached Bible fragment at Deuteronomy 32. A clearer view of the larger legal script is needed to place the main text.

- **[MPO 4889](https://sok.riksarkivet.se/bildvisning/R1004889)** ([beech 4](beech.md#4)). At upper left in Bild 2, the note on the three Herods begins with Antipater’s son and continues with Antipas. The damaged lemma looks like diebus Herodis, shared by Luke 1.5 and Matthew 2.1, so it cannot by itself extend the catalogue’s tentative identification of Luke 1.1–4. Albert the Great on Luke 1.5 lists the rulers and then their victims, so a witness matching the genealogy and its adjoining gloss is still needed.

- **[MPO 5002](https://sok.riksarkivet.se/bildvisning/R1005002)** ([maple 1](maple.md#1)). On Bild 1 the question about dying before baptism belongs to the Ordinary Gloss on Job 36:31 (Basel Bible, part III, f. 67v, m), one verse earlier than MPO’s range for the large script. It belongs to the Job leaf itself. The dark rectangle sewn along the lower edge of Bild 3 shows traces of writing but yielded no connected words after contrast adjustment, so the separate piece needs a close photograph under different lighting.

- **[MPO 8089](https://sok.riksarkivet.se/bildvisning/R1008089)** ([willow 8](willow.md#8)). On Bild 3 the strip at the upper left reads saluum me fac et … above square notation when turned clockwise. A Cantus Index search finds these words in several settings of Psalm 53:3, including the introit g00783 and the gradual verse g00810a, and also in Sana me domine. The exposed notes below belong to another line and Bild 2 supplies no secure continuation, so a matching cut with the staff above the words or the next phrase is needed.

- **[MPO 8137](https://sok.riksarkivet.se/bildvisning/R1008137)** ([ash 2](ash.md#2)). In Bild 3 the right gloss moves from the angels’ company to envy of equals, superiors and inferiors. Comparison with the Basel Bible (part I, f. 41r) clarifies odium felicitatis aliene where the first reading had dolor, but this is within the Genesis gloss already catalogued. Only slivers of script show at the inner edges of Bilder 2 and 3, and a photograph into the sewing would be needed to isolate a line belonging to the unidentified strip.

- **[MPO 8636](https://sok.riksarkivet.se/bildvisning/R1008636)** ([maple 6](maple.md#6)). On Bild 1 the large O spans the gap between the two rightmost views, with ‘L’amor’ below and what looks like ‘Contra primus’ at the foot of the rightmost view. The music around ‘O florens rosa’ gave no secure match to the openings by Tourout, Frye or Ghiselin, and the short vernacular cue does not establish ‘Lamor de moy’. A photograph showing the clef and the missing notes at the fold would allow a longer melodic comparison.

- **[MPO 9800](https://sok.riksarkivet.se/bildvisning/R1009800)** ([birch 4](birch.md#4)). The smaller hand below the left column on Bild 2 connects resting from servile work on Sunday (ab operibus servilibus cessamus) with prayer for the dead (pro defunctis). At the corresponding discussion of Monday Mass in Durand’s Rationale IV.1.29, Paris Arsenal 191, f. 52va, and the Strasbourg 1488 print, f. 47rb, pass directly to Tuesday. Phrase searches found no source for the addition, which could next be checked against the variant readings in Davril and Thibodeau’s edition at IV.1.29 and the marginalia of other annotated copies.

- **[MPO 10974](https://sok.riksarkivet.se/bildvisning/R1010974)** ([beech 3](beech.md#3)). At the red C low in the left column of Bild 1, the question on divine order takes up prius et posterius before the blue paragraph sign and returns to it just below. Aquinas and Richard of Middleton both discuss order third in Book I, distinction 20 of their Sentences commentaries, but Aquinas begins with Augustine on the assignment of places and Richard with the powers of the soul. A witness matching the first argument and its transition to Secundo sic is needed.

- **[MPO 11396](https://sok.riksarkivet.se/bildvisning/R1011396)** ([ash 1](ash.md#1)). On Bild 1 the bishop summons the Christians and a woman tells him about a goldsmith. On Bild 2 the mountain moves toward the Nile, and the [6 October apparatus](https://www.prologmanuscript.org/content_kr.php?page=197d) already records this [Swedish witness](https://www.prologmanuscript.org/sigla.php) as Ш25, including ‘our sins’ in place of ‘your threat’. The [8 October story of the deacon Raphael](https://www.prologmanuscript.org/content_kr.php?page=199b) on the right of Bild 3 is also collated, and the Dorotheus entry on the left of Bild 4 needs checking against the 2010 Synaxarion, p. 185, and the [separate strip that fills the gap](https://www.diva-portal.org/smash/get/diva2:1265372/FULLTEXT01.pdf#page=11) before any further claim.

- **[MPO 11509](https://sok.riksarkivet.se/bildvisning/R1011509)** ([birch 5](birch.md#5)). On Bild 1 the right scrap appears to have ‘proconsules Nicola…’ and ‘Conrado’ on successive lines, and the lower left scrap seems to name Boniface. Searches for the Stigsjö vestment and a comparison with Lübeck council lists gave no secure combination of names, act or date. A sharper photograph of the surnames on the right could allow a search by pairs of officials in municipal charters.

- **[MPO 11618](https://sok.riksarkivet.se/bildvisning/R1011618)** ([larch 3](larch.md#3)). On Bild 2, f. IIv, the central column beside VIII asks about oaths in spiritual cases. The citations Cum dilecti (§ Nos vero), Pastoralis, Continebatur and Attestationes occur together in Hostiensis, Summa aurea II, De iuramento calumniae (1570), f. 130v, but the argument then diverges. The move from spiritual cases to appeals at IX follows Liber Sextus 2.4.1 § 2 and 2.4.2, so the next test is to find a commentary with these numbered questions and compare its treatment of procurators with MPO 11587.

- **[MPO 11633](https://sok.riksarkivet.se/bildvisning/R1011633)** ([cedar 6](cedar.md#6)). The Latin discussion of riches on Bild 1 passes from Job to the rich fool of Luke 12. Searches for *de sua magna anxietate* in Corpus Corporum and the Internet Archive did not place it. A parallel for the sequence of examples could identify the sermon. The Swedish paper pasted on the reverse belongs to a [separate play](#a-swedish-play-on-the-reverse).

- **[MPO 11644](https://sok.riksarkivet.se/bildvisning/R1011644)** ([birch 2](birch.md#2)). On Bild 2 the section on conduct condenses Hugh of Saint Victor’s De meditatione III.1. It follows the distinction between pure and orderly thoughts through the example of thinking about prayer while reading, but skips Hugh’s example of Amnon and recasts the instructions on affections. A witness joining this abridgment to the preceding material and the division of vanity into four would help identify the collection.

- **[MPO 11645](https://sok.riksarkivet.se/bildvisning/R1011645)** ([cedar 1](cedar.md#1)). On Bild 4 the writer compares two apostles to princes defending a city, pairing intellect with faith and affection with charity before quoting Psalm 46:10. Bild 1 treats the Incarnation as an act of writing, with the Virgin as parchment and Gabriel as messenger. Schneyer lists several sermons on the princes of the psalm, so a comparison of their treatment of the two apostles and the adjoining Matthew 19 passage is still needed.

- **[MPO 11647](https://sok.riksarkivet.se/bildvisning/R1011647)** ([ash 7](ash.md#7)). On Bild 1 the first two lines appear to end ‘et cuniculis dicunt superatam’ by comparison with Osbern of Gloucester’s Repetitiones, and the last gloss is ‘Cupes, cibi lautiores’. Osbern separates the tunnel quotation, the three Cunctari glosses and the food entries (c 107, 436–438, 386 and 390), and even Munich Clm 14584, f. 28r, puts Cupedia before Cunctor. To identify the compilation, look for a glossary that places Cunctipotens immediately before Cupedia and follows the short Augustine quotation with Cupes.
