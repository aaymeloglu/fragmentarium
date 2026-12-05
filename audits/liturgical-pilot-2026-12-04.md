# Liturgical pilot of 4 December 2026

Twelve records of liturgical fragments were drawn at random to find out whether such records
are worth working on; seven passed screening. The yield is a sample of one small pool, described below, not a success rate
for the method.

## The pool

The catalogue sweep of 24 November 2026 lists 864 unattempted records whose title names a kind
of liturgical book. That figure does not count unidentified texts: 776 of the rows are there only
because the word "unknown" stands in a field such as Place of origin. The catalogue text was
fetched for a sample (25 of 567 Hauptstaatsarchiv Stuttgart records, 10 of 68 Staatsarchiv
Ludwigsburg records, and all 229 others). Every Stuttgart and Ludwigsburg record sampled has a
full description by Waltraud Götz with the feast and chant incipits, most with Cantus IDs. Of the
229 others, 182 state their contents in some field. That leaves 47 records that give a kind of
book and nothing about what is on the leaf: 29 leaves or bifolia and 18 strips or scraps, most of
them in the Rijksarchief te Antwerpen and the Regionaal Archief Alkmaar. The Stuttgart and
Ludwigsburg figure is an extrapolation from the sample.

## Selection and screening

Twelve of the 47 were drawn at random (fixed seed; eight leaves, four strips) and none was
swapped out. A screening session read each catalogue description, looked at native-size samples
and checked for an earlier description (the Fragmentarium record, MMFC for Flemish holdings, a
web search by shelfmark, and the holding library's record as far as it could be reached: the
Antwerp finding aids were not consulted, the Alkmaar search did not produce an archive catalogue
page, and Derolez's printed catalogue, cited under Results, was unavailable for Ghent):

| Outcome | Records |
|---|---|
| Readable; no content description found in the sources checked | F-11iy, F-opd5, F-67kj, F-ufo0, F-fnwv, F-ache, F-3p1e |
| Already described (title names Ash Wednesday and Lent, from the Utrecht 2011 supplement) | F-aqvv |
| Too little text (strips) | F-ddpm, F-o61z, F-4tx0 |
| Images not served (HTTP 404) | F-ze3h |

Only the seven in the first row received research ledger rows.

## First readings

A helper session that did not read or search the text chose the tile areas and masked modern
labels, stamps and later inscriptions. Seven fresh reader sessions read one packet each from
images alone. The readings were frozen as `liturgy1-2026-12-04-image-only` and committed before
any source search.

Limits: the coordinator had seen the catalogue text of all records and the screening notes.
Several readers listed their packet directory, checked image sizes or made contrast-stretched
crops of their tiles; each says so in its response. One reader's closing command listed the
names of the other response files without opening them. The readers' model is recorded as the
session model and was not verified from their transcripts. On F-opd5 the mask over a
sixteenth-century inscription covers faded text in lines 2-5 of the verso.

## Research

Five research sessions took one or two records each, text first (`tools/cantus.py`), reporting
content (items, feast, service) apart from use or origin. Each proposed a placement for every
record, in about ten minutes and 35 to 70 tool calls a record. `tools/mdzsearch.py` failed for
one session.

## Checks

The coordinator read one matched passage per record on the image, knowing the claim. Two fresh
readers then transcribed 70 neutral crops (64 readings the results lean on or that the research
sessions asked to have checked, and 6 controls) with no transcription or source. Of the 64:
17 supported, 17 partly, 13 not supported, 17 unread. The coordinator reread the disputed crops;
the image decided, not the count.

What the check changed:

- F-3p1e, identified to partial: a line the research session read as "damianus anthimus" reads
  "gaudentibus angelis" for both readers and the coordinator. No saint's name other than Cosmas
  and Damian (in a rubric) is read on the strip; the Lambert and Michael placements and a
  comparison with one Utrecht antiphoner are not reported as findings. The control crop for this
  record failed, so its other negatives are weak.
- F-ache, identified to partial: a hymn cue and a versicle were withdrawn, and the responsory is
  uncertain. A feast of the Cross is read; the Invention with the 3 May commemoration is probable.
  The first image-only reader transcribed the red commemoration rubric "alexandro. / euentio. et
  theodolo."; the coordinator read the names in the collect; the crop readers did not recover
  them in their crops.
- F-opd5: the weekday number, an initial letter and an extra word in the postcommunion are not
  stated.
- F-11iy, F-67kj, F-ufo0, F-fnwv: single variants and one psalm cue withdrawn; the
  identifications stand. On F-fnwv the saint's name is not read as a word in any crop: the feast
  rests on the match of the responsories and lessons with the office of St Anne.

## Results

| Record | Catalogue | Result |
|---|---|---|
| F-11iy | Missal | identified: noted breviary, Matins of the Invention of St Stephen and of St Lawrence |
| F-opd5 | Missal | identified: missal, Mass of *Dominica ii*, count unspecified, then probably a weekday entry, day unread |
| F-67kj | Antiphonal | identified: end of the office of St Lambert, antiphon for St Maurice |
| F-ufo0 | Sequentiarium | identified: sequentiary or sequence section, *Laudes Salvatori* (Easter) and the close of *Lauda Sion* (Corpus Christi); sequence for John the Baptist, possibly *Sancti Baptistae Christi praeconis* |
| F-fnwv | Missal | identified (long strip): noted Office book of breviary type, Matins of St Anne; the two small pieces are unidentified prose, possibly scholastic, probably from a different book |
| F-ache | Noted missal | partial: noted Office book, a feast of the Cross, probably the Invention |
| F-3p1e | Breviary | partial: noted breviary, Vespers rubric and opening of an unidentified Magnificat antiphon for Cosmas and Damian; the rest unconfirmed |

Three of the four records catalogued as missals carry Office material. No use or origin is
established for any record: the leaves carry widespread chants, or the comparison rests on one
inventory. A. Derolez, Medieval Manuscripts: Ghent University Library (2017), p. 280, cited by
the Ghent record for F-ache, could not be consulted. Novelty is not claimed beyond the places
checked at screening. Catalogue dates are attributed metadata and calendar dates are the
conventional feast assignments; none of the seven establishes a new manuscript date, local use,
place of origin or previously unknown witness.

## What the pilot shows

Of twelve random records, seven were readable with no content description found in the sources
checked, five reached an identification
of their contents and two a partial. The work is quick because the texts are standard and
indexed. What it adds is the content of the leaf (feast, service, items, a corrected kind of
book), not a use or a place. The pool it applies to is the 47 records, 35 of them not drawn for screening.
