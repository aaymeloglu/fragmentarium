# Prompts for a batch

| File | Given to | Purpose |
|---|---|---|
| `first-reading.md` | every reader, inside its packet as `PROMPT.md` | how to read and what to return |
| `reader-brief.md` | an isolated reader session | which packets to read and where to write |
| `research-brief.md` | a research session | how to find and prove an identification |
| `document-brief.md` | a research session on deeds, charters, letters or grants | the regest, dating, and where such acts are recorded |
| `report-brief.md` | the research session that made an identification | the public report and its files |

Words in angle brackets (`<checkout>`, `<cache>`, `<responses>`, `<evidence>`,
`<research>`, `<reports>`, `<batch>`) are working directories and the batch's
reading-name prefix; fill them in when handing a brief out. Keep the briefs,
the image cache and the tile mapping away from readers.

For Swedish MPO numbers use the [MPO batch tools](../tools/MPO.md).

For Fragmentarium F-numbers, run a batch in this order.

1. Choose records: `tools/survey.py` lists the records not yet attempted with
   their native image sizes and makes contact sheets. A record it flags SIB
   shares a shelfmark with a ledger record: look at that record first, since
   the two may be one leaf or one already examined. Read each record's
   catalogue description, including a linked full description
   (`tools/catalogue.py`), before choosing it and before choosing what to
   image (METHOD.md). Confirm which object in the image is the fragment.
   Contact sheets mislead about legibility both ways; before rejecting or
   choosing a record on them, run `tools/probe.py <F-id> OUTDIR --enhance`,
   which measures each object's text lines and cuts a native-resolution
   sample to look at. Point it at a strip on a coloured or marbled cover
   with `--canvas N --box x0,y0,x1,y1`, and flip an offset with `--flip`.
   Run `uv run python tools/start_searchd.py` from this checkout. Share
   the selected port with the research sessions.
2. `tools/acquire_batch.py`, then `tools/register.py`.
3. `tools/tilepacket.py`, with null grids so it sizes the tiles; it refuses a
   packet of more than 45 images. Mask modern transcriptions, pencilled
   identifications and notes naming a host volume or year in the spec
   (`tilepacket.py --help`). One fresh session per packet, with
   `reader-brief.md`. A reader that reaches the image limit leaves a hand-off
   file; start a fresh reader on the same packet with that file named in its
   brief, until the packet is read. Send a reader back for any tile it did not
   open. Do not freeze a packet before it is read.
4. `tools/readings.py freeze-batch`, commit, and only then start research.
5. Research sessions with `research-brief.md`, one to three records each. Stop
   a session that has no candidate to test after about half an hour. Send a
   session back when it stopped with a named candidate untested, giving it
   the candidates to read on the page.
6. For each proposed identification, the coordinator reads one matched passage
   on the manuscript image and, where there is one, the source's page image.
   For archival documents, also run the word check on the reports' crops:
   `tools/wordcheck.py make` pools them into shuffled neutral sets for two
   fresh readers with no transcription, and `tools/wordcheck.py pair` lines
   their answers up by crop. Reread every disagreement on the image and correct
   the reading or mark it uncertain; the image decides, not a majority. A
   checker with the report open tends to confirm its readings of single words.
7. `report-brief.md` for those that hold, whose result includes the
   `fragmentarium` block; the coordinator writes the block for each partial
   (CONVENTIONS.md, "Report and record format"); `tools/record.py` for every record;
   combine the work entries in `data/scholarship.json` for the published IDs,
   sharing a reference where the same evidence and limits apply; rebuild the
   site; write the batch note in `audits/`.
8. Follow the [independent review instructions](../AGENTS.md#independent-review-of-findings).
   If a model from another provider already reviewed the proposed findings
   during the batch, use that review in the handoff.
