# Working in this repository

This repository identifies medieval manuscript fragments that
[Fragmentarium](https://fragmentarium.ms/) catalogues as unidentified. A person
using it will usually ask for something like "identify F-xxxx", "find a few
promising fragments and work on them", or "run a batch". Do the setup below
first, then carry on with the request without waiting to be asked again.

## Setup, at the start of every session

Run this before the first tool command, even if the checkout looks ready. It
takes well under a second when nothing has changed.

1. **uv.** Check `uv --version`. If it is missing, tell the person in one line
   that you are installing [uv](https://docs.astral.sh/uv/) (Astral's Python
   project manager, installed per user, no admin rights) and install it:
   - macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`, or
     `brew install uv` if Homebrew is present;
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`.

   The installer puts `uv` in `~/.local/bin`; if the shell still cannot find
   it, call it by that path for the rest of the session.
2. **Environment.** `uv sync --frozen`. This downloads Python 3.13 if the
   machine lacks it and installs the locked dependencies (pytest, Pillow,
   numpy) into `.venv/`. Nothing is installed system-wide. Always run tools as
   `uv run python tools/<name>.py`, never with a system `python3`.
3. **Check.** `uv run python -c "import PIL, numpy"`. On failure, show the
   person the error rather than working around it.
4. **Search service.** Once research starts, run
   `uv run python tools/start_searchd.py` from this checkout. It checks
   health and reuses a matching service or starts one in the background.
   If another service occupies the port, use the same alternate
   `--port` for the launcher and `tools/search.py`. Internet Archive and Corpus
   Corporum search work without a key. Google Books search through the service
   needs `GOOGLE_BOOKS_API_KEY` in its environment. If the launcher reports
   `"google_books_key": false`, say once
   that Google Books phrase search is unavailable and how to add it (a free key
   from the Google Cloud console, exported before starting the session), then
   proceed with the other sources. Never ask the person to paste a key into
   the conversation.

5. **Manuscript corpus (optional).** Run `uv run python tools/comma.py status`.
   - `installed` or `partial`: CoMMA search is available ([tools/COMMA.md](tools/COMMA.md)).
   - `declined`: the person has said no on this machine. Do not ask again.
   - `absent`: ask once, before research starts, in a sentence or two. CoMMA
     is the machine-read text of about 32,800 medieval manuscripts and finds
     texts that were never printed. It needs a 27 GB download into
     `~/.cache/fragmentarium/comma`, which takes 15-60 minutes depending on
     the connection, and search works without it. If yes, run
     `uv run python tools/comma.py fetch --yes` in the background and carry on.
     If they would rather try one 2 GB part first, use `fetch --parts 6 --yes`.
     If no, run `uv run python tools/comma.py decline`.
   - `incomplete`: an interrupted download. Rerun `fetch --yes`, which resumes.

The work needs network access to library IIIF servers and search sites, and a
model that can look at images. Do not install anything beyond the above
without asking.

## Doing the research

For manuscript research, read [METHOD.md](METHOD.md) and
[CONVENTIONS.md](CONVENTIONS.md) once. METHOD gives the workflow and stopping
conditions; CONVENTIONS owns the evidence and reporting rules. For code or
maintenance tasks, read only the references relevant to the change.

The essential obligations are to inspect images for transcription claims,
preserve original readings, distinguish source assistance, and support each
claim with the evidence actually checked. Research tactics are adaptable.
Tool availability is not a reason to mislabel evidence or repeat failed work.

Every identified or partial result ships with the fields for the Fragmentarium
record: a `fragmentarium` block in its `data/fragments.json` row (title,
persons, tags, content items, bibliography), written in Fragmentarium's own
field names so the finding can be passed back to the catalogue. Write it with
the result, not later; CONVENTIONS.md ("Report and record format") gives the
fields, `tools/record.py` refuses a result without one, and CI checks it.

For each published identification in either collection, check the current title
and attribution against a specialist reference. Add the ID to a matching entry in
`data/scholarship.json` or write a new one, including any unresolved question
([CONVENTIONS.md](CONVENTIONS.md#work-titles-and-attributions)). Recheck it when
the identification changes.

Every identified result also ships with `passages` when its source has a photograph
that can be cropped: one matching passage, on the fragment and in the source, which
the site shows side by side at the top of the page. Prepare and look at it with
`tools/passages.py` ([CONVENTIONS.md](CONVENTIONS.md#report-and-record-format)).

Where to begin, by request:

- **One named fragment** (`F-xxxx` or a fragmentarium.ms link): check
  `data/fragments.json` for an earlier attempt, then follow METHOD from step 1.
- **"Find something to work on"**: `uv run python tools/survey.py --cache
  <dir> --sheets <dir>/sheets` lists records not yet attempted, with image
  sizes, and makes contact sheets. If the latest `data/unidentified-*.csv` is
  months old, offer to refresh it with `tools/sweep.py` first.
- **A batch**: [prompts/README.md](prompts/README.md).
- **Archival documents** (deeds, charters, letters, grants): research with
  [prompts/document-brief.md](prompts/document-brief.md) instead of the research brief.

An independent first reading needs a separate session or subagent that sees
only the images ([FIRST_READINGS.md](FIRST_READINGS.md)). If your agent cannot
start one, say so and label the reading as assisted.

## References, when needed

| Task | Reference |
|---|---|
| Run a batch of fragments end to end | [prompts/README.md](prompts/README.md) |
| Acquire images or preserve an independent reading | [FIRST_READINGS.md](FIRST_READINGS.md) |
| Where to search, and how to reach each source | [RETRIEVAL.md](RETRIEVAL.md) |
| Understand earlier findings and limits | the relevant fragment report, or `audits/` |

These references are not a reading checklist. Keep reports and candidate-bearing
repository context away from an isolated first reader.

## Checks before committing

Local checks need no API key:

```sh
uv run pytest -q
uv run python tools/readings.py check --base origin/main
uv run python docs/_build_site.py
```

Run the relevant checks before submitting changes; include the generated site
when reports or data change.

## Independent review of findings

For a PR that changes findings, verdicts, counts or the method used to
produce them, request one independent review. Choose the strongest available
model from a different provider than the one that produced the findings.
Use Fable, Astra or Neon. A fresh session with the same provider does not
qualify. Skip this step for changes limited to labels, wording, documentation
or setup.

Ask the reviewer to check the proposed claims against the manuscript images
and comparison sources, flag unsupported attributions and verify the counts.
An independent review covering those claims during the batch counts. Opening
the PR does not trigger another review. An image-only first reading is a
separate step.

Evaluate the feedback, apply the corrections you agree with and rerun the
relevant checks. In the handoff, name the reviewer model, describe what it
checked and explain any suggestions you declined. If no eligible model is
available, say that the independent review is outstanding.

## Repository hygiene

Do not commit images, credentials, private conversation text, or absolute local
paths. Use public source links. Public reports state current findings; history
belongs in Git or audits. You may commit, push branches and open or update
pull requests for the requested work without further permission. Merge only
with the person's explicit approval. Contacting a library or Fragmentarium requires an explicit
request; a research task by itself does not authorize sending messages.
