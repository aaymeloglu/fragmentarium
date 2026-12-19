# Where to search

Choose the source most likely to hold the text; this is not an order of work.
[METHOD.md](METHOD.md) says how to use a hit, and [CONVENTIONS.md](CONVENTIONS.md)
what it proves. Search distinctive connected prose of four to eight words. A hit
is a lead: read the page before relying on it.

| Source | Reach it with | Good for |
|---|---|---|
| Google Books | `searchd.py` `/gb?q=` (needs `GOOGLE_BOOKS_API_KEY` in the service's environment). `tools/gbwithin.py <volume id> '"phrase"'` then searches inside one volume and gives printed page numbers, with no key, also for snippet-view books in copyright. | Anything printed, above all after 1250. Snippets and volume ids, not page images. |
| Munich digital library (MDZ) | `tools/mdzsearch.py '"phrase" "phrase"'`, no key. | OCR full text of incunables and prints to about 1700; has found texts a Google Books phrase search missed. |
| Internet Archive | `searchd.py` `/ia?q=`. Google Books scans are often mirrored as `bub_gb_<volume id>`; a volume's OCR is at `archive.org/download/<id>/<id>_djvu.txt`. | Editions and repertories in full text. |
| Corpus Corporum | `searchd.py` `/cc?q=&index=p` (paragraph) or `index=s` (sentence); accepts `NEAR/N`. | Patrologia Latina and other early and high-medieval Latin. Thin for scholastic and late texts. |
| Corpus Middelnederlands | `tools/mnlsearch.py 'phrase'` (whole words; `.*` inside a word, `--cql` for gaps), no key. | About 370 Middle Dutch works in verse and prose. Spelling is not normalised; try variants. |
| Referenzkorpus Mittelhochdeutsch | Download the corpus (v2.1 is at zenodo.org/record/13982324) and search its normalised text locally; there is no phrase search to call. Handschriftencensus (handschriftencensus.de) lists German manuscripts and fragments by work. | Middle High German to about 1350; whether a German fragment is already recorded. |
| Sermon repertory | `tools/schneyer.py '"theme words"' '"word word word"~8'` searches Schneyer (1150-1350) volume by volume. | Sermon incipits. An incipit is a lead; compare the sermon body. |
| Manuscript text (CoMMA) | `tools/comma.py search --passage '...' --passage '...'`, or a query file for many fragments in one pass; optional 27 GB local corpus; [instructions](tools/COMMA.md). | Machine-read text of about 32,800 digitised manuscripts, mostly in French libraries. Finds unprinted texts (commentaries, apparatus, sermon cycles, compilations) that no edition search can reach. Rank by margin over the shuffled baseline, then collate the manuscript. |
| Manuscript catalogues | `tools/hspsearch.py '"incipit words"'` for German collections, with links to digitised copies; manuscripta.at for Austria (in November 2026 it refused every request, from scripts, a browser and outside servers alike, with a bare 403: record it as untested); Biblissima and ARCA for France. | Unprinted works: find a digitised manuscript and collate. |
| Regesta Imperii | `tools/ri.py search 'words' --from YYYY-MM-DD --to YYYY-MM-DD` over the project's open-data export (CC BY; `fetch RI_alles` for every series). | Regests of royal and imperial acts and of Chmel's Friedrich III collection, with permalinks. The website itself refuses scripts. |
| BnF manuscripts | `tools/bnf.py 'Latin 15972' info`, then `overview`, `tiles` or `crop` with `--canvas N`. gallica.bnf.fr refuses scripts; this uses BnF's API host. | Reading a named Paris manuscript for comparison. No text search of Gallica's printed books. |
| Incunable copies | `tools/gw.py <GW number>` lists libraries holding a digitised copy. | Reading the page behind a snippet. |
| Liturgical chant | `tools/cantus.py text 'words'` gives Cantus IDs from standard texts (incipit, then anywhere in the text); `cid <id>` counts the feasts, services and genres of every manuscript in the Cantus Index network that has the chant; `next <id>` the chants that usually follow; `seq <id> <id> ...` how many inventories have a whole run; `ms 'words'` searches Cantus Database manuscript readings in their own spelling. No key. | Confirming and placing a chant once read: the feast, whether the book served the Mass or the Office, how widespread it was. Near complete for antiphons, responsories and Mass chants; thin for hymn strophes, tropes and plays, where a miss means little. Not readings, orations or sermons. |
| Chant melody | `tools/cantus_melody.py 'VOLPIANO'`, with `--transpose` if needed; [instructions](tools/MELODY.md). | Searches inside tunes in both Cantus melody and manuscript indexes. Useful when music survives but words do not; requires readable pitched notation. |
| Subject sources | Corpus Thomisticum, Gloss-e, Friedberg's canon law, Analecta Hymnica, and the like, directly. | Their own fields. |

Start the shared service once. Use [the client](tools/search.py) to display hits
from Google Books, Internet Archive or Corpus Corporum. An optional `--cache DIR`
keeps successful responses for the batch. Omit it to bypass the disk cache.

```sh
uv run python tools/start_searchd.py   # uses GOOGLE_BOOKS_API_KEY if set
uv run python tools/search.py gb '"phrase one" "phrase two"'
uv run python tools/search.py ia '"phrase one"'
uv run python tools/search.py cc '"phrase one"' --index s
```

The launcher checks `/health` on 127.0.0.1 port 8790. It reuses the same
`searchd.py` version across checkouts and requires Google Books support if
you supplied a key. `started` tells you whether it launched a new background
process. It leaves existing listeners alone. For a port conflict, choose a
free port and pass e.g. `--port 8791` to both the launcher and the client.
To run in the foreground and stop with Ctrl-C, use `uv run python tools/searchd.py`.

The service holds the key, caches results and spaces Google Books calls, so sessions that
use it need no credential. Google Books has a daily quota and fails
intermittently; when it does, use the other sources and say which searches were
not run.

Do not fetch books.google.com page or image addresses: bursts have triggered
captchas that also broke the search service. Treat a blocked or restricted
source as unavailable, not as a negative result.

For a reading too uncertain for a phrase search, or to compare one passage
across several downloaded texts, see [tools/MATCHING.md](tools/MATCHING.md).
