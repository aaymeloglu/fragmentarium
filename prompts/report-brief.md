# Writing up an identified fragment

For each fragment named to you, write three files in `<reports>/`. Do not touch
the repository checkout.

## 1. `<F-id>.README.md`, the public report

Follow the "Writeup" and "Report and record format" sections of
`CONVENTIONS.md`, and take two existing reports in `fragments/` as models of
length and tone.

- Title: `# <F-id>: <Author>, *<Work>*, <locus>`.
- An opening paragraph stating the finding plainly.
- A paragraph on the catalogue record (link
  `https://fragmentarium.ms/overview/<F-id>`; institution, shelfmark, size,
  catalogue date and title): whether its description fits and what it already
  said.
- Three bullets:
  - **Identification:** status and confidence; the diagnostic basis; the
    alternatives considered and why they are not the containing work; any
    difference of wording or version stated here, not further down.
  - **Transcription:** link the image-only first reading and the
    source-assisted reading
    (`https://github.com/aaymeloglu/fragmentarium/blob/main/fragments/<F-id>/readings/<batch>-image-only.json`
    and `...-source-assisted.json`); which lines were reread and by whom, which
    rest on the first reading; "Accuracy has not been measured."
  - **Verification:** who compared what with what kind of evidence. You are "a
    research reader". Leave one line `COORDINATOR CHECK: <the best single
    passage, its canvas and native box, and the address of the source page
    image>` for the coordinator to replace with what they checked. State the
    gaps in coverage. If a person has reviewed the reading or the match, name
    them and what they checked.
- `## Textual evidence`: where the manuscript passages are (public image
  address from `acquisition.json`, canvas label, native-pixel box); a two-column
  table of manuscript reading against source text for the passages collated; a
  paragraph on the differences; the edition or manuscript used, with public
  page links and the basis of its attribution.
- A closing section for leaf order, other items in the images, and what is not
  claimed (date, origin, version, novelty).

The report is a standalone account of present findings. No history of the
research, no mention of agents or passes. No local file paths. Absolute dates.
Plain hyphens or commas, not long dashes. Explain a technical term in a few
words on first use. Say "verbatim" or "line by line" only of passages that were
checked that way. Every claim must be one your research file supports.

Before handing the report in, look for these claims. Independent reviews of
earlier batches found each of them more than once, in reports whose
identification was right:

- A date for the fragment taken from something else: a cover label or binding
  date, the years in a table, a worked example, the date of the edition
  compared. These date that thing; say so, and leave the copy's date open
  unless the fragment itself dates it.
- A relation to another copy inferred from variants: "not copied from",
  "independent of", "abridged" or "expanded". Omissions, substitutions and
  word order show that two texts differ, not which came first or whether one
  depends on the other.
- An alternative excluded on a test that does not reach it: a commentary
  rejected by comparing the text it comments on, a witness excluded because it
  is reworded when a reworking could still draw on it, a candidate dismissed
  on its incipit alone.
- A role read beyond the words: a sealer, witness or requested authority made
  into the lord, owner or party; a name or title supplied from an outside
  record where the image does not show it.
- Use, origin or authorship stated more firmly than the comparison allows: a
  feature shared with one use is not exclusive to it until other uses of the
  region have been checked.

Rewrite such a claim as what the evidence shows, or move it to what is not
claimed.

## 2. `<F-id>.assisted.txt`, the source-assisted reading

Plain text: a first line saying it is source-assisted and which lines you
reread on the image, then the manuscript lines relied on, with canvas and
native box, uncertainty marked.

## 3. One entry for `results.json`

Give the coordinator this object for the fragment, which `tools/record.py`
applies:

```json
{"status": "identified", "confidence": "high",
 "identification": "<Author, Work, locus, short>",
 "kind": "<theology | law | science | arts | liturgy>",
 "note": "<three to five sentences: evidence, who checked what, differences, limits>",
 "verify": "<one public address of the edition or manuscript compared>",
 "report": "<F-id>.README.md", "assisted": "<F-id>.assisted.txt",
 "sources": ["<citation with page or locus for each source used>"],
 "reason": "<one sentence: why the reading was revised with the source>",
 "passages": "<the pair printed by tools/passages.py, or omit it when no source photograph can be cropped>",
 "fragmentarium": {"title": "<Author, Work>", "subtitle": "<locus>",
   "persons": [{"role": "Author", "name": "<Author>"}],
   "content": [{"locus": "<the record's canvas labels>", "text_language": "Latin",
     "title": "<Author, Work, locus>", "persons": "<Author>",
     "description": "<place in the work; Inc./Expl. when continuous>",
     "remarks": "<witness or edition compared, differences, leaf order, what is open>"}],
   "bibliography": ["<edition or manuscript compared, with pages>"]}}
```

Write the work entry for `data/scholarship.json` to
`<reports>/<F-id>.scholarship.json` as described in
[CONVENTIONS.md](../CONVENTIONS.md#work-titles-and-attributions). Keep provisional
names qualified in the title and out of unqualified author fields.

`fragmentarium` is required: the fields for the Fragmentarium record, in the
form `CONVENTIONS.md` ("Report and record format") describes. Give only what
the catalogue record should change or add; leave out fields that would repeat
it, and leave out `dated`, `places` or `liturgica` unless the evidence
supports them.

`passages` puts one matching passage at the top of the page, on the fragment and
in the source side by side. Write a draft and check it with
`tools/passages.py`: `leaf` and `source` give the images, `view` helps choose
the crops, `sheet` shows the pair at page size, and `pair` prints the value for this
field. CONVENTIONS.md describes the fields and when to omit them.

`kind` sorts the record on the site: theology (Bible, commentary, sermons,
saints' lives, devotion), law, science (medicine, natural science, computus),
arts (philosophy, grammar, classical and vernacular literature) or liturgy.
An archival document gives `"document": true` instead.

Write it to `<reports>/<F-id>.result.json`. Reply with the file names only.
