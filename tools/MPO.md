# Swedish MPO batches

The [original 450](../audits/mpo-random-6/README.md) have all been screened.
Use a new selection or name the records and questions to revisit. Check the
current [ledger](../data/mpo.json) and earlier audits first.

Use [mpo_batch.py](mpo_batch.py) with a new plan for each batch. The plan
replaces copying a previous batch’s generator and editing its row offsets.
Use `tally` to check outcomes by MPO number. The six completed draws share
[one parameterized test](../tests/test_data.py) with separate checks for
exceptional records.

## Survey and prepare

Give each batch a private work directory. Keep the catalogue, images, packet
plan, searches and reviewer notes outside Git. Start with a JSON file containing
the selected numbers, for example `{"draw":[4340,4341]}`. The numbers below
illustrate the format. An existing draw file also works. Keep any committed
draw unchanged and edit a private copy for packet assignments.

```sh
work="$HOME/.cache/fragmentarium/work/my-batch"
plan="$work/selection.json"
uv run python tools/mpo_batch.py fetch "$plan" "$work"
```

The default input is the cached public [MPO v1.1 CSV](https://zenodo.org/records/24537476).
Use `tools/fetch_mpo.py` for the latest public release and pass its file
with `--catalogue` if different. Keep the release number with the batch.
The tool saves the full selected rows in `catalogue.json` and fetches the IIIF
manifests and photographs. A retry can reuse them offline. Some v1.1 rows have
an archive number different from the MPO number. Use the viewer and manifest
in the row. The tool requires a matching Swedish manifest label for these
records. It rejects conflicting label numbers and repeated image series in
the draw. Inspect the labelled contact sheets and native images. Check the host shelfmark, related leaves
and which text is still unidentified. Use only photographs suitable for a
blind reading. Exclude views with modern transcriptions or identifying notes.

Add a `packets` object to the private plan. Each triple gives the MPO number,
**one-based Bild number** and counterclockwise rotation in degrees. Use
0, 90, -90 or 180. Each view occurs once and every selected record must appear.

```json
{"draw":[4340,4341],"packets":{"ash":[[4340,1,0],[4340,2,0]],"elm":[[4341,1,-90]]}}
```

Run `uv run python tools/mpo_batch.py prepare "$plan" "$work"`.
The tool fixes the packet assignments in `packet-plan.json`. Use a fresh work
directory if you change them. Give each fresh reader only the numbered PNGs
in its own folder under `readers/`. Keep the maps and all other context separate.
Ask the reader to open every image, describe the location, and transcribe
a connected passage, retaining uncertain expansions and gaps. Use a heading
`## 1`, `## 2` and so on, a blank line, a layout note, then another blank line
and four spaces before each transcribed line. Save each complete response
unchanged as `responses/ash.md`, `responses/elm.md`, etc. outside the reader folders.

## Preserve and search

Confirm the readers worked in isolation and inspected every image. The command
checks mapping, image bytes and response structure. Only the response and its
public provenance belong in the audit. Inspect them before committing.

```sh
audit=audits/mpo-my-batch
uv run python tools/mpo_batch.py freeze "$plan" "$work" "$audit" --attest-isolated
```

Commit the frozen readings before searching. Run
`uv run python tools/readings.py check --base origin/main` to check preservation
against the same base as a PR. It protects existing response and metadata pairs
(`.md` and `.json` under `audits/mpo-*/`), the four pilot responses and
`audits/mpo-*-draw.json`. Keep corrections in reports or the batch README.
You can add new packets without changing the originals.

The following commands use the optional [CoMMA corpus](COMMA.md).
Inspect the query text before searching.
The generator joins hyphenated lines, expands parentheses and splits at
bracketed gaps. A record without usable indented text can have no query.

```sh
uv run python tools/mpo_batch.py queries "$plan" "$audit" > "$work/queries.json"
uv run python tools/comma.py search "$work/queries.json" --preflight
uv run python tools/comma.py search "$work/queries.json" --json > "$work/results.json"
uv run python tools/search.py comma "$work/results.json" MPO4340
```

For web sources use the [search client](../RETRIEVAL.md). Check any comparison
on the actual page. Follow [CONVENTIONS](../CONVENTIONS.md) and the
[independent review instructions](../AGENTS.md#independent-review-of-findings).
Distinguish the excerpt read before the search from any later reading, even on
the same photograph.

## Reconcile

Keep one private `findings/NUMBER.json` per selected record. Include numeric
`n` and either the proposed `title` or an `open` explanation. After updating
the ledger, run the following check.

```sh
uv run python tools/mpo_batch.py tally "$plan" "$work/findings"
```

For every published MPO ID, check the work title and attribution against a
specialist reference. Add the ID and evidence to [the work entries](../CONVENTIONS.md#work-titles-and-attributions).
For a binding strip, distinguish its text from the catalogue title of the host.

Then add the side-by-side passage to each identified record whose source has a
photograph that can be cropped. Draft the pairs, look at them at page size and
record them ([CONVENTIONS](../CONVENTIONS.md), "Report and record format").

```sh
uv run --group images python tools/passages.py sheet "$work/pairs.json" "$work/sheets"
uv run --group images python tools/passages.py apply "$work/pairs.json"
```

The tally checks IDs and outcomes against the ledger regardless of row order. It
doesn't publish findings or decide whether the evidence is sufficient.
