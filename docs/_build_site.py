#!/usr/bin/env python3
"""Build the GitHub Pages site from the Fragmentarium and MPO ledgers and fragments/*/README.md.

Python 3, standard library only. From the repo root:

    python3 docs/_build_site.py

Writes docs/index.html, docs/passages.html and docs/<id>.html (one page per published report, rendered from
the fragment folder's README). Thumbnails load directly from the holding library's IIIF server.
"""
import calendar
import datetime
import html
import json
import posixpath
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO = "https://github.com/aaymeloglu/fragmentarium"

STYLE = """
:root { --ink:#1f1b16; --muted:#6b6259; --accent:#8a3b12; --rule:#d9d0c3; --bg:#faf6ef; --surface:#fff; --serif:Georgia,'Times New Roman',serif; --mono:ui-monospace,Menlo,Consolas,monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --ink:#e8e1d6; --muted:#a39b90; --accent:#e0956a; --rule:#3b352f; --bg:#171411; --surface:#1f1b17; } }
:root[data-theme="dark"] { --ink:#e8e1d6; --muted:#a39b90; --accent:#e0956a; --rule:#3b352f; --bg:#171411; --surface:#1f1b17; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font-family:var(--serif); font-size:17px; line-height:1.55; }
.wrap { max-width:1200px; margin:0 auto; padding:24px 16px 64px; }
h1 { font-size:34px; font-style:italic; color:var(--accent); margin:8px 0 4px; }
h2 { font-size:24px; color:var(--accent); margin:32px 0 10px; }
h3 { font-size:19px; margin:24px 0 8px; }
p.lede { color:var(--muted); max-width:80ch; margin:0 0 20px; }
a { color:var(--accent); }
table.idx { width:100%; border-collapse:collapse; background:var(--surface); border:1px solid var(--rule); }
table.idx th, table.idx td { text-align:left; vertical-align:top; padding:10px 12px; border-bottom:1px solid var(--rule); }
table.idx th { font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
table.idx img { width:80px; height:auto; display:block; border:1px solid var(--rule); background:#ddd; }
table.idx td.thumb { width:104px; }
table.idx .where { color:var(--muted); font-size:14px; }
table.idx .cat { color:var(--muted); font-size:14px; font-style:italic; }
.badge { display:inline-block; font-size:11.5px; letter-spacing:.08em; text-transform:uppercase; border:1px solid var(--accent); color:var(--accent); padding:3px 8px; border-radius:3px; white-space:normal; }
.badge.medium { opacity:.8; } .badge.low { opacity:.6; } .badge.none { border-color:var(--muted); color:var(--muted); }
.skip { position:absolute; left:-999px; top:8px; z-index:10; background:var(--surface); color:var(--ink); padding:8px 12px; border:1px solid var(--rule); border-radius:4px; }
.skip:focus { left:8px; outline:2px solid var(--accent); outline-offset:2px; }
main { overflow-wrap:break-word; }
h1 { overflow-wrap:normal; }
nav + main h1 { overflow-wrap:break-word; }
.scroll { overflow-x:auto; max-width:100%; }
.scroll:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
.crumbs { font-size:14px; color:var(--muted); margin-bottom:8px; }
.credit { font-size:13px; color:var(--muted); margin-top:28px; max-width:90ch; }
article .scroll { margin:12px 0 18px; }
article table { border-collapse:collapse; margin:0; font-size:15px; background:var(--surface); border:1px solid var(--rule); }
article th, article td { text-align:left; vertical-align:top; padding:6px 10px; border-bottom:1px solid var(--rule); }
article th { font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
article tr.item th { font-size:14px; color:var(--ink); background:var(--bg); padding-top:10px; }
article code, article pre { font-family:var(--mono); font-size:14px; }
article pre { background:var(--surface); border:1px solid var(--rule); padding:12px; overflow-x:auto; white-space:pre-wrap; }
article ul { padding-left:22px; } article li { margin-bottom:6px; }
details { margin-top:24px; } summary { cursor:pointer; color:var(--accent); }
button.sort { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; background:none; border:0; padding:0; cursor:pointer; text-align:left; }
article blockquote { border-left:3px solid var(--rule); margin:12px 0; padding:2px 14px; color:var(--muted); }
table.sortable th { white-space:nowrap; }
th[aria-sort=ascending] button.sort, th[aria-sort=descending] button.sort { color:var(--accent); }
table.burndown td:first-child { white-space:nowrap; }
th .filter { position:relative; display:inline-block; margin-left:6px; }
th .filter > button { font:inherit; font-size:11px; color:var(--muted); background:none; border:0; padding:0; min-width:24px; min-height:24px; margin:-4px 0; cursor:pointer; }
.scroll.menus { min-height:260px; }
th.filtered, th.filtered .filter > button { color:var(--accent); }
.menu { position:absolute; right:0; top:26px; z-index:5; min-width:190px; background:var(--surface); border:1px solid var(--rule); border-radius:6px; padding:8px; box-shadow:0 4px 16px rgba(0,0,0,.12); text-transform:none; letter-spacing:0; font-size:15px; color:var(--ink); }
.menu[hidden] { display:none; }
.menu label { display:flex; gap:8px; align-items:center; padding:5px 6px; border-radius:4px; cursor:pointer; white-space:nowrap; }
.menu label:hover { background:var(--bg); }
.menu .count { margin-left:auto; color:var(--muted); font-size:13px; }
.menu button.all { font:inherit; font-size:13px; color:var(--accent); background:none; border:0; padding:4px 6px 2px; cursor:pointer; }
.shown { color:var(--muted); font-size:14px; margin:0 0 8px; }
.controls { display:flex; flex-wrap:wrap; gap:10px 16px; align-items:center; margin:0 0 10px; font-size:15px; }
.controls input, .controls select { font:inherit; color:var(--ink); background:var(--surface); border:1px solid var(--rule); border-radius:4px; padding:5px 8px; }
.controls input { flex:1 1 260px; min-width:0; }
.controls select { max-width:100%; min-width:0; }
.empty { color:var(--muted); margin:16px 0; }
.controls .shown { margin:0; }
@media (max-width:700px) { body { font-size:16px; } table.idx td.thumb { display:none; } table.idx td { padding:8px; } }
"""


PAIR_STYLE = """
.pair { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr)); gap:20px; margin:20px 0; max-width:1000px; align-items:start; }
.pair figure { margin:0; min-width:0; }
.pair img { width:100%; max-height:340px; object-fit:contain; object-position:left top; display:block; }
.pair figcaption { font-size:15px; line-height:1.45; margin-top:7px; }
.pair q { font-style:italic; quotes:none; }
"""
INDEX_STYLE = """
.wrap { padding-top:16px; }
p.lede { max-width:104ch; margin-bottom:16px; }
.section-head { display:flex; align-items:center; gap:14px; margin:16px 0 10px; }
.section-head h2 { margin:0; font-size:22px; line-height:1.25; }
.section-head::after { content:""; flex:1; border-top:1px solid var(--rule); }
.section-head a, .action { order:1; font:inherit; font-size:15px; color:var(--accent); text-underline-offset:3px; }
.action { background:none; border:0; padding:4px 0; cursor:pointer; text-decoration:underline; }
.discoveries { display:grid; grid-template-columns:repeat(3,1fr); gap:24px; margin-bottom:17px; }
.discovery { display:grid; grid-template-columns:104px 1fr; align-items:center; gap:14px; color:inherit; text-decoration:none; line-height:1.35; }
.discovery img { width:100%; height:122px; object-fit:cover; background:var(--rule); border-radius:3px; }
.discovery small { display:block; font-size:13px; color:var(--muted); }
.discovery strong { display:block; font-size:19px; color:var(--accent); margin:3px 0 5px; }
.discovery:hover strong, .discovery:focus-visible strong { text-decoration:underline; text-underline-offset:3px; }
.discovery .description { display:block; font-size:15px; }
#catalogue { scroll-margin-top:12px; }
#kind { display:flex; flex-wrap:wrap; gap:6px; margin:0 0 12px; }
#kind button { flex:auto; font:inherit; font-size:14px; padding:7px 8px; background:var(--surface); color:var(--ink); border:1px solid var(--rule); border-radius:4px; cursor:pointer; }
#kind span { margin-left:3px; color:var(--muted); font-variant-numeric:tabular-nums; }
#kind button:hover { border-color:var(--accent); }
#kind [aria-pressed=true] { color:var(--bg); border-color:var(--accent); background:var(--accent); }
#kind [aria-pressed=true] span { color:inherit; }
.controls { gap:10px 14px; }
.controls input, .controls select { flex:1 1 270px; font-size:16px; height:38px; }
.controls .shown { font-size:15px; }
.action:disabled { color:var(--muted); text-decoration:none; cursor:default; }
:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
/* The view switch uses the existing catalogue heading line. */
#views:not([hidden]) { display:flex; gap:20px; }
#views button {
  font:inherit; color:var(--muted); background:none; border:0; padding:5px 0;
  border-bottom:2px solid transparent; cursor:pointer; white-space:nowrap;
}
#views button[aria-pressed=true] { border-color:var(--accent); color:var(--accent); }
#views button:hover { color:var(--accent); }
#catalogue tbody tr.group { display:table-row; }
#catalogue .group td { padding:0; }
#catalogue .group button {
  display:flex; width:100%; align-items:center; gap:10px; background:none; padding:6px 14px 6px 10px;
  font:inherit; text-align:left; color:var(--ink); cursor:pointer; border:0;
}
#catalogue .group button:focus-visible { outline-offset:-3px; }
#catalogue .group button::after {
  content:""; width:7px; height:7px; border:solid var(--accent); border-width:0 1.5px 1.5px 0;
  transform:rotate(-45deg); margin:0 4px; flex:none;
}
#catalogue .group button[aria-expanded=true]::after { transform:rotate(45deg); }
#catalogue .group button[aria-expanded=true] { background:var(--bg); }
#catalogue .group-picture { flex:none; margin-right:10px; }
#catalogue .group-picture > img { width:40px; height:40px; object-fit:cover; border-radius:2px; }
#catalogue .group b { font-size:16px; }
#catalogue .group small:not(.updated) { display:block; color:var(--muted); font-size:14px; }
#catalogue .group .count { margin-left:auto; color:var(--muted); white-space:nowrap; font-variant-numeric:tabular-nums; }
#catalogue .member .thumb { box-shadow:inset 3px 0 var(--rule); }
#catalogue .by-work .member .prefix { position:absolute; clip-path:inset(50%); width:1px; height:1px; overflow:hidden; }
#catalogue .by-work .member .report { font-weight:bold; }
#catalogue table.grouped thead { visibility:collapse; }
#catalogue .group .updated { margin:0; font-size:13px; }
@media print {
  #catalogue tbody tr.group { display:none; }
  #catalogue .member[hidden] { display:table-row; }
}
@media (max-width:760px) {
  #catalogue tbody tr.group:not([hidden]) { display:block; padding:0; }
  #catalogue .group td { display:block; }
  #catalogue .group button { padding:10px; }
  #catalogue .group-picture { margin-right:4px; }
  #catalogue .group .count { font-size:14px; }
  #catalogue table.grouped thead { display:none; }
  #catalogue .group .unit { position:absolute; clip-path:inset(50%); width:1px; overflow:hidden; }
  #catalogue .group .updated { display:block; white-space:normal; }
  #catalogue .group .count { max-width:24%; }
  #catalogue .member .thumb { box-shadow:none; }
  #catalogue .member { box-shadow:inset 3px 0 var(--rule); }
  #views:not([hidden]) { gap:14px; }
}
@media (max-width:600px) {
  #catalogue .section-head h2 { position:absolute; clip-path:inset(50%); }
  #views button { font-size:16px; padding-block:8px; }
  #catalogue .section-head { gap:6px; }
}
@media (max-width:360px) {
  #views:not([hidden]) { gap:10px; }
  #views button { font-size:15px; }
}

#catalogue table { table-layout:fixed; font-size:15px; line-height:1.3; overflow-wrap:anywhere; }
#catalogue th, #catalogue td { padding:3px 10px; vertical-align:middle; }
#catalogue th, #catalogue thead td { padding-block:7px; background:var(--bg); }
#catalogue .thumb { width:60px; padding-right:0; }
#catalogue .thumb a { display:block; width:40px; }
#catalogue .thumb a > img { width:40px; height:40px; object-fit:cover; border-radius:2px; }
#catalogue .enlargement { position:fixed; z-index:5; padding-left:8px; }
#catalogue .enlargement img {
  object-fit:contain; border:1px solid var(--rule);
  background:var(--surface); box-shadow:0 6px 22px #0004; border-radius:4px;
}
@media print { #catalogue .enlargement { display:none; } }
#catalogue th[data-sort-key=fragment] { width:33%; }
#catalogue th[data-sort-key=date] { width:172px; text-align:right; }
#catalogue tbody tr:hover, #catalogue tbody tr:focus-within { background:var(--bg); }
#catalogue .report { font-size:16px; line-height:1.2; text-decoration:none; }
#catalogue .report:hover, #catalogue .shelf:hover { text-decoration:underline; text-underline-offset:2px; }
#catalogue .shelf { color:var(--ink); text-decoration:none; }
#catalogue .where { display:block; margin-top:1px; }
#catalogue .source { white-space:nowrap; }
#catalogue .date { text-align:right; color:var(--muted); font-variant-numeric:tabular-nums; }
#catalogue .date span { display:none; }
#catalogue details { margin:0; font-size:14px; }
#catalogue summary { color:var(--accent); line-height:1.45; }
#catalogue summary span { color:var(--muted); }
#catalogue summary:hover { text-decoration:underline; text-underline-offset:2px; }
#catalogue .cat { margin:4px 0; line-height:1.45; font-style:normal; color:var(--ink); }
#catalogue .cat b { font-weight:normal; color:var(--muted); }
@media screen {
  #catalogue .identification:not(:has(details[open])) .report {
    display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;
  }
}
@media (max-width:760px) {
  #catalogue table, #catalogue thead, #catalogue tbody { display:block; }
  #catalogue thead tr { display:flex; align-items:center; justify-content:space-between; background:var(--bg); border-bottom:1px solid var(--rule); }
  #catalogue th[data-sort-key] { border:0; width:auto; font-size:11px; padding:0; }
  #catalogue .sort { padding:12px 10px; }
  #catalogue thead .thumb { display:none; }
  #catalogue th[scope=col] { position:absolute; clip-path:inset(50%); }
  #catalogue tbody tr:not([hidden]) { display:grid; grid-template-columns:44px minmax(0,1fr); gap:5px 10px; padding:12px 10px; }
  #catalogue tbody tr + tr { border-top:1px solid var(--rule); }
  #catalogue td { grid-column:2; padding:0; border:0; }
  #catalogue tbody td.thumb { display:block; width:auto; grid-column:1; grid-row:1 / 4; }
  #catalogue .date { font-size:13px; text-align:left; }
  #catalogue .identification:not(:has(details[open])) .report { -webkit-line-clamp:3; }
  #catalogue .date span { display:inline; }
  #catalogue summary { padding-block:3px; }
}
/* The tint marks a change at the source. Keep the label visible without colour. */
#catalogue { --updated-bg:#edf4e9; --updated-ink:#355f40; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) #catalogue { --updated-bg:#212e23; --updated-ink:#b7d5ac; }
}
:root[data-theme="dark"] #catalogue { --updated-bg:#212e23; --updated-ink:#b7d5ac; }
.controls #catalogue-status { flex:0 1 222px; }
#catalogue tbody tr[data-status=updated] { background:var(--updated-bg); }
#catalogue tbody tr[data-status=updated]:is(:hover,:focus-within) { box-shadow:inset 3px 0 var(--updated-ink); }
#catalogue .updated { display:block; color:var(--updated-ink); font-size:13px; }
#catalogue .change { margin-top:5px; }
#catalogue .change a { color:var(--updated-ink); }
@media (max-width:760px) {
  #catalogue .updated { display:inline; margin-left:8px; }
}
@media (max-width:620px) {
  .controls #catalogue-status { flex:1 1 100%; }
}
@media (max-width:1030px) {
  .discovery { grid-template-columns:75px 1fr; gap:10px; }
  .discovery img { height:108px; }
  .discovery strong { font-size:17px; }
  .discovery .description { font-size:14px; }
}
@media (max-width:800px) {
  .discovery { grid-template-columns:1fr; align-content:start; }
  .discovery img { height:85px; }
  .discovery .description { display:none; }
}
@media (max-width:620px) {
  .wrap { padding-top:6px; }
  h1 { font-size:27px; line-height:1.2; margin-bottom:8px; }
  p.lede { font-size:15px; line-height:1.4; }
  .section-head { gap:7px; }
  .section-head h2 { font-size:19px; }
  .section-head a, .action { font-size:14px; }
  .discoveries { grid-template-columns:1fr; gap:9px; margin-bottom:16px; }
  .discovery { grid-template-columns:75px 1fr; }
  .discovery img { height:54px; }
  .discovery strong { margin:2px 0 0; }
  #kind button { padding:6px 7px; font-size:14px; }
  .controls { gap:8px 12px; }
  .controls input, .controls select { flex-basis:100%; }
}
"""


def page(title, body, crumbs="", foot="", *, image_credit=None, extra_style=""):
    if image_credit is None:
        image_credit = "Images are served by the holding libraries through IIIF and are not stored in this repository; rights remain with the institutions named on each Fragmentarium record."
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" href="favicon.svg" type="image/svg+xml" sizes="any">
<style>{STYLE}{extra_style}</style></head>
<body><a class="skip" href="#main">Skip to content</a><div class="wrap">{crumbs}<main id="main">{mark_notes(body)}</main>
<footer>{foot}<p class="credit">{image_credit} Source and data: <a href="{REPO}">{REPO}</a>.</p></footer>
</div></body></html>
"""


# --- language of quoted text -------------------------------------------------------------------
# Reports quote Latin (and, for charters, German) inside English prose. Each italic span, quotation,
# transcription block and table cell is tested, and tagged only when the words themselves settle it:
# a word list and inflectional endings for Latin, function words and spellings for German. Anything
# unsettled stays untagged, since a wrong language is worse for a screen reader than none.
STOP = set("""the of and to for with from by on or are was were this that these those her its not but it be been which who
 their there here have had after before between under over into one two three all any both each other only same such than then very
 thus plus drum combat acrobat estate basis thesis analysis emphasis paris louis denis francis
 der das und für zur zum von vom im über ein eine einer eines einem einen nach auf aus bei mit zu den dem ist sind wird oder nicht auch als
 van het een ende voor naar op niet dat ons hem wel sinen ic sijn
 le la les du sur pour dans une aux au ou où avec sans ses son sa leur ce cette
 il lo gli di del della dello dei degli delle nel nella con dal dalla che
 el los las y al por para
 college library museum university press journal review studies study medieval history manuscript manuscripts catalogue catalog saint
 missal breviary psalter sacramentary gospel gospels bible book books volume letters latin german dutch french italian english greek
 church court order orders text texts edition notes note end red blue line lines leaf fol recto verso column
 illegible cropped cancelled erased above below margin blank lost hole torn word words letter letters unresolved rubric initial
 trimmed damaged right left top bottom
 william john peter paul thomas robert richard henry charles""".split())
LATIN = set("""et est non ad ut cum sed ex ab enim autem quia quod sunt eius super sicut nos vos ego hoc hic haec hec ille illa illud iste ista
 ipse ipsa ipsum nec neque vel uel aut atque ac etiam sive seu ergo igitur tamen nunc iam tunc ubi ubique unde ita sic quam quem quos quas
 quo qua qui cui cuius quis quid quae que inter ante post sine pro contra apud propter secundum usque nisi quoque cumque vero quidem ibi
 inde item idem eadem eam eum eos eas illi isti eo
 omnis omnes omnia omnium omnibus omnem omni deus dei deo deum dominus domini domino dominum domine sanctus sancti sancte sancta sanctum
 sanctorum sanctis sanctos beatus beati beata beate beatae pater patris patrem patri filius filii filium filio spiritus spiritu rex
 regis regem lex legis legem liber libri libro librum libros sermo sermones sermonem sermonum homo hominis hominem homines hominum
 nobis vobis mihi michi tibi sibi meus mea meum mei meam meo tuus tua tuum tui tuam tuo tuis tue tuos tuorum suus sua suum sui suam suo
 suis noster nostra nostrum nostri nostris nostro nostram nostre nostras vestri vestrum
 esse fuit erat erant erit sit sint fecit fecisti dixit dicit dicitur dicta ait vidit venit vivit ecce amen alleluia christus christi
 christo christum iesus iesu ihesus ihesu mariae marie petri ecclesia ecclesiae ecclesie ecclesiam episcopi episcopus martyris
 martyrum virginis virgo apostoli apostolorum sacerdos sacerdotes omnipotens sempiterne dilectissimi
 summa glossa ordinaria legenda aurea biblia sacra postilla lectura tabula expositio tractatus opus operis historia vita speculum
 decretum decreti decretorum decretalium corpus iuris canonici civilis missale breviarium graduale antiphonale psalterium libellus
 quaestio quaestiones questio questiones sententiae sententiarum commentaria commentarius epistola epistolae epistolas evangelium
 evangelia evangelii homilia homiliae analecta hymnica regesta digesta codex dominica feria officio officia aevi
 prima primo primum primus secunda secundo secundus tertia tertio tertius quarta quarto sexta nona unum unus duo tres quattuor quinque
 sex septem octo novem decem duodecim magna magnum magnus bona bonum bonus mala malum
 caelum caeli caelo celi celum celo terra terram terrae anima animae animam cor corde cordis verbum verbi verba lux lumen lumine nomen
 nomine gratia gratiam misericordia misericordiam gloriam laus laudes dies diem nocte nox hodie semper miserere exaudi audi audite
 venite veni ora orate libera salva salve ave benedic benedicite benedictus benedicta laudate cantate confitemini iubilate exsultate
 gaudete gaudeamus excita domus domum domo populus populi populum populo gentes gentium angelus angeli angelorum mundi mundo mundum
 saecula saeculorum seculorum salus salutis salutem pax pacem pace vitae vitam vite mortis mortem morte peccata peccatorum peccatum
 fides fidei fidem fide spes caritas caritatem veritas veritatem iustitia iustitiam potestas potestatem potentiam facies faciem facie
 quando quomodo quare cur num utrum circa extra infra supra intra iuxta prope coram ultra bene male multum magis minus satis sub
 adhuc quasi scilicet nemo fratres frater fratrum carissimi vir viri virum mulier mulieris rei rem res rerum causa causam causae genus
 generis pars partem partis parte locus loci loco locum tempus temporis tempore annus anni anno annos annis mensis hora horam horae
 monte lapides lapide felix flos ars finis mens aqua via vias patrologia latina graeca
 fit dico dicis dicunt dicere dicens dixi oportet debet debent potest possunt possit habet habent habere facit faciunt facere fieri
 videtur patet sequitur nota queritur quaeritur respondeo respondet incipit explicit alter alterum aliud alia alii aliis aliquid
 erga ipsum ipso ipsi ipsis ipsam principio natura naturam crux crucem crucis salue siue uero uidelicet videlicet mane nihil nichil
 nulla nullus nullum tantum tanta tantam totum tota totam talis tale tales modo modum forma formam materia materiam ratio rationem
 ratione exemplum capitulum capitulo titulus titulo rubrica textus lectio lectionem oratio orationem antiphona responsorium
 versus psalmus psalmo hymnus introitus offertorium communio collecta praefatio missa missam officium vesperas matutinum
 oremus dominum iesum sanctam sancto sanctae beato beatum virgo virginem mater matris matrem filia filiam sponsa
 nostrum uester uestri uobis uos michi nichilominus propterea deinde postea antea interim simul statim iterum saepe sepe
 numquam nunquam semper ubicumque quicumque quodcumque quaecumque qualis quantum quot tot adeo ideo idcirco quapropter
 primo secundo tertio quarto quinto sexto septimo octavo nono decimo""".split())
NEUTRAL = set("""de in a e o i per si se me te tu es id dum des die is his an at has ne da hi maria anna iacob jacob israel david ierusalem jerusalem sion syon opera
 corona gloria data media una ss s d m n l v x c ii iii iv vi vii viii ix xi xii xiii xiv xv""".split())
ENDING = re.compile(r"(?:\w{2}(?:orum|arum|ibus|ntur|ensis|enses|ionis|ionem|iones|ionibus|tatis|tatem|oris|orem|isti|ntes|ntem|ntis|ndi|ndum|ndis|itas|tudo|bant|sset|bilem|[ae]uit|ebat|abat|tiam)"
                    r"|\w{3}(?:tur|ium|mus|unt|vit|tio|xit|bus)|\w{4}(?:liter|que)|\w{2}(?:ius|ii|ae|um|us)|\w{3}is|\w+issim\w+)$")
NOT_ENDING = re.compile(r"(?:ous|aus|ismus|[tbhd]nis|ennis|ois|ais|ique|ount|thum|tion)$")
FOREIGN = re.compile(r"(?!kal|kar|kyr)\w*k|[wäöüßéèêëçàâôîïûùñøåœ'’]|sch(?!ol|ism|em|a)|(?:y|ing|tion|ness|ment|ly|ed|ous|ism|ful|ght|ck|sh|ll|ld|rd|nd|ng|wn|gh|ough|eit|ung)$")
GERMAN = set("""und vnd vnnd unnd der die das daz den dem des zu ze von vonn mit auch ouch wir ich sein seiner oder nach als ir vnser unser
 vnnser für fur vmb umb auf auff vf ain ainen ainem ainer ein einen einem einer ist sind hat haben so wie bey bei durch nit nicht sol
 soll sollen wellen sy sie zur zum vom über aus""".split())
NOT_GERMAN = STOP - GERMAN - {"was", "had", "het"} | {"nederlanden", "nederlandse", "nederland"}
GERMAN_SHAPE = re.compile(r"[äöüß]|sch|tz|ck|(?:ung|heit|keit|lich|ig|en|er)$|^v[nm]")
TITLE_ARTICLE = re.compile(r"(?:Die|Der|Das|Des|Den|Dem|Ein|Eine|Het|Le|La|Les|Il|Lo|The)\s+[A-ZÄÖÜ]")
EDITORIAL = re.compile(r"\((?:red|blue|sic|\?)[^)]*\)|\{[^}]*\}|\[[^\]]*\b(?:red|blue|rubric|initial|hole|fold|gap|line|interlinear|margin|"
                       r"above|cropped|trimmed|illegible|erased|cancelled|blank|lost)\b[^\]]*\]", re.I)
NUMERAL = re.compile(r"\w?[ivxlcdm]{2,}")  # roman numerals and sigla built on them
CORE_ENGLISH = set("the of and with from to for are was this that which by".split())
# Latin words that are also English ones: alone they settle nothing.
ENGLISH_TOO = set("item post super extra ultra circa minus male sex pro contra bonus corpus genus locus opus".split())
# Latin words an English sentence about a manuscript uses: a run made only of these is left alone.
ENGLISH_PROSE = ENGLISH_TOO | set("""incipit explicit fit genesis vita codex versus via status apparatus vellum bifolium folium
 medium synopsis siglum sigla""".split())
# Latin words that Italian or French also has: on a page whose manuscript text is Italian or French they settle nothing.
ROMANCE_TOO = frozenset("""non qui que et est sua suo sui mea tua terra anima vita via causa prima bona mala gratia hora ora ave
 salve veni pace morte parte corde fide ante contra quando""".split())
# Set per page from the record's text languages. German is not offered where the manuscript text is Dutch, which the
# German test cannot tell apart.
offer_german, shared = True, frozenset()


def page_languages(row=None):
    global offer_german, shared
    named = " ".join(it.get("text_language") or "" for it in ((row or {}).get("fragmentarium") or {}).get("content", []))
    offer_german = "Dutch" not in named
    shared = ROMANCE_TOO if "Italian" in named or "French" in named else frozenset()


def words(s):
    """Lower-case words of a quotation, with expansions and supplied letters closed up: d(omi)n(u)s -> dominus."""
    s = re.sub(r"\bde of\.(?: del\.)?", "de officio ", EDITORIAL.sub(" ", html.unescape(s)))  # legal citation, not "of"
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.sub(r"[()\[\]?]", "", s).lower())


def kind(w):
    """L: Latin by word list or ending; n: could be several languages; X: not Latin; u: no evidence."""
    if w in NEUTRAL or w in shared or len(w) == 1:
        return "n"
    if w in LATIN:
        return "L"
    if NUMERAL.fullmatch(w):
        return "n"
    if w in STOP or FOREIGN.search(w):
        return "X"
    if ENDING.search(w) and not NOT_ENDING.search(w):
        return "L"
    return "u"


def language(s):
    """'la', 'de' or None for a span that is a quotation, title or reading and nothing else."""
    ws = words(s)
    if not ws or TITLE_ARTICLE.match(s.strip()) and not all(w in GERMAN or GERMAN_SHAPE.search(w) for w in ws[:2]):
        return None
    ks = [kind(w) for w in ws]
    strong, unknown, other = ks.count("L"), ks.count("u"), ks.count("X")
    if TITLE_ARTICLE.match(s.strip()) or len(ws) == 1 and ws[0] in ENGLISH_TOO:
        latin = False
    elif not other:
        # A short span needs most of its words settled; a longer one is settled by a quarter of them.
        latin = (strong >= 1 and unknown <= strong + (strong + unknown >= 3)
                 or strong + unknown >= 6 and strong >= 0.25 * (strong + unknown))
    else:
        # A long passage may hold a stray abbreviation or editor's word, never English function words.
        latin = (len(ws) >= 12 and other <= 0.05 * len(ws) and strong >= 0.35 * (strong + unknown)
                 and not CORE_ENGLISH.intersection(ws))
    if latin:
        return "la"
    function = sum(w in GERMAN for w in ws)
    shaped = sum(w not in GERMAN and bool(GERMAN_SHAPE.search(w)) for w in ws)
    if (offer_german and len(ws) >= 3 and function >= 1 and (shaped or function >= 3) and function + shaped >= 0.5 * len(ws)
            and strong <= 0.25 * len(ws) and not any(w in NOT_GERMAN for w in ws)):
        return "de"
    return None


WORD = re.compile(r"[^\W\d_]+(?:\([^\W\d_]+\)[^\W\d_]*)*")


def latin_runs(text):
    """Wrap runs of Latin inside English prose: at least two adjacent words, each Latin on its own evidence."""
    out, pos = [], 0
    tokens = []
    for m in WORD.finditer(text):
        w = (words(m.group()) or [""])[0]
        tokens.append((m.start(), m.end(), kind(w) if w else "u", w))
    i = 0
    while i < len(tokens):
        j = i
        while j < len(tokens) and tokens[j][2] in "Ln" and (j == i or text[tokens[j - 1][1]:tokens[j][0]] == " "):
            j += 1
        a, b = i, j
        while a < b and tokens[a][2] == "n" and not (text[tokens[a][0]:tokens[a][1]] in ("De", "In") and b - a > 1):
            a += 1
        while b > a and tokens[b - 1][2] == "n":
            b -= 1
        latin = [t[3] for t in tokens[a:b] if t[2] == "L"]
        if len(latin) >= 2 and not ENGLISH_PROSE.issuperset(latin):
            out += [text[pos:tokens[a][0]], '<span lang="la">', text[tokens[a][0]:tokens[b - 1][1]], "</span>"]
            pos = tokens[b - 1][1]
        i = max(j, i + 1)
    return "".join(out) + text[pos:]


QUOTED = re.compile(r'"([^"]*)"|“([^”]*)”|(?<![\w(])\'(?=\w)([^\']+?)(?<=\S)\'(?!\w)')


def prose_lang(text, runs=True):
    """Text between tags: tag whole quotations where the words settle the language, then Latin runs in what is left."""
    rest = latin_runs if runs else str
    out, pos = [], 0
    for m in QUOTED.finditer(text):
        inner = next(g for g in m.groups() if g is not None)
        lang = len(inner) >= 3 and language(inner)
        if lang:
            start = m.start() + 1
            out += [rest(text[pos:start]), f'<span lang="{lang}">', inner, "</span>"]
            pos = start + len(inner)
    return "".join(out) + rest(text[pos:])


def mark_lang(fragment, runs=True):
    """Add lang to the italics, quotations and Latin runs of one rendered block."""
    parts = re.split(r"(<[^>]+>)", fragment)
    closed = []  # end tags of open <code> and of elements already given a language: their text is left alone
    rest = latin_runs if runs else str
    quoting = False  # a "..." quotation opened before a tag and not yet closed
    for n, part in enumerate(parts):
        if n % 2:
            if part == "<i>":
                end = next((k for k in range(n + 2, len(parts), 2) if parts[k] == "</i>"), None)
                lang = end and language(re.sub(r"<[^>]+>", "", "".join(parts[n + 1:end])))
                if lang:
                    parts[n] = f'<i lang="{lang}">'
                    closed.append((end, "</i>"))
            elif part.startswith("<code"):
                closed.append((None, "</code>"))
            elif closed and part == closed[-1][1] and closed[-1][0] in (None, n):
                closed.pop()
        elif part and closed:
            quoting ^= part.count('"') % 2
        elif part:
            head = tail = ""
            if quoting:
                inner, mark, part = part.partition('"')
                head, quoting = rest(inner) + mark, not mark
            if part.count('"') % 2:
                part, mark, inner = part.rpartition('"')
                tail, quoting = mark + rest(inner), True
            parts[n] = head + prose_lang(part, runs) + tail
    return "".join(parts)


# An editor's note inside a tagged reading ("[red initial]", "{red, unread}") is English. A bracket that touches a letter
# is an expansion or a supplied reading ("[for]matur") and is left alone.
NOTE = re.compile(r"(?<!\w)(?:\[[^\[\]<>]*\]|\{[^{}<>]*\}|\([^()<>]*\))(?!\w)")
NOTE_WORD = re.compile(r"\b(?:the|with|from|this|red|blue|brown|lines?|right|left|margin|text|image|canvas|page|caret|read|unread|omitted|"
                       r"heading|rubric|initial|gloss|words?|uncertain|unresolved|illegible|signs?|stroke|above|below|abraded|erased|"
                       r"cancelled|cropped|trimmed|hole|blank|lost|torn|smudged|hand)\b")
NOTE_PART = re.compile(r"((?:,|:|(?<!&amp)(?<!&quot)(?<!&lt)(?<!&gt);)\s*)")


def mark_notes(body):
    """Mark the English part of editors' notes inside Latin and German readings: in "[cum, above the line]" not the cum."""
    def note(m):
        parts = NOTE_PART.split(m.group()[1:-1])
        return m.group()[0] + "".join(f'<span lang="en">{x}</span>' if NOTE_WORD.search(x) else x for x in parts) + m.group()[-1]
    return re.sub(r'(<(i|span|pre|blockquote) lang="(?:la|de)">)(.*?)(</\2>)',
                  lambda m: m.group(1) + NOTE.sub(note, m.group(3)) + m.group(4), body, flags=re.S)


def cell_lang(cell):
    """A table cell that is one reading, optionally after a short locator ('p. 114.5-9: ...'), is tagged whole."""
    if "<" in cell:
        return mark_lang(cell, runs=False)
    head, sep, rest = cell.partition(": ")
    if not sep or len(head) > 60:
        head, rest = "", cell
    lang = len(words(rest)) >= 3 and language(rest.strip('"“” '))
    return f'{head}{sep}<span lang="{lang}">{rest}</span>' if lang else mark_lang(cell, runs=False)


# --- a small Markdown subset: headings, paragraphs, lists, pipe tables, fenced code, blockquotes, inline code/bold/italic/links
LINK = r"\[((?:[^\[\]]|\[[^\[\]]*\])+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)"


def inline(s, base=""):
    """`base` is the report's folder in the repository, for resolving relative links."""
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)

    def link(m):
        text, url = m.group(1), m.group(2)
        if not re.match(r"https?://", url):
            if not re.search(r"\.\w+$", url.split("#")[0]):
                return m.group(0)  # bracketed reading notation such as "[...](?)", not a link
            url = f"{REPO}/blob/main/" + posixpath.normpath(posixpath.join(base, url))
        return f'<a href="{url}">{text}</a>'
    s = re.sub(LINK, link, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"(?<![\"'>=\w/])(https?://[^\s<)]+)(?![^<]*</a>)", r'<a href="\1">\1</a>', s)
    return s


def md_to_html(text, base=""):
    def inline_(x):
        return mark_lang(inline(x, base))
    out, i, lines = [], 0, text.splitlines()
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            code = "\n".join(lines[i + 1:j])
            lang = language(code)
            out.append((f'<pre lang="{lang}">' if lang else "<pre>") + html.escape(code) + "</pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            lvl = min(len(m.group(1)) + 1, 4)
            out.append(f"<h{lvl}>{inline_(m.group(2))}</h{lvl}>")
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            cells = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
            if len(cells) >= 2 and all(re.match(r"^:?-{2,}:?$", c) for c in cells[1] if c):
                head, body = cells[0], cells[2:]
            else:
                head, body = None, cells
            # A wide table scrolls inside its own box, which the keyboard can reach; its column headings name it.
            named = [re.sub(r"<[^>]+>", "", inline(c, base)) for c in head if c.strip()]
            label = "Table: " + ", ".join(named) if named else "Table"
            t = [f'<div class="scroll" role="group" aria-label="{html.escape(html.unescape(label))}" tabindex="0"><table>']
            if head:
                # A corner cell with no heading is a plain cell, not an empty header.
                t.append("<tr>" + "".join(f"<th>{inline_(c)}</th>" if c.strip() else "<td></td>" for c in head) + "</tr>")
            for r in body:
                t.append("<tr>" + "".join(f"<td>{cell_lang(inline(c, base))}</td>" for c in r) + "</tr>")
            t.append("</table></div>")
            out.append("".join(t))
            continue
        if re.match(r"^\s*[-*]\s+", ln):
            top = len(ln) - len(ln.lstrip())
            items = []  # [text, [sub-item texts]]
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                nested = len(lines[i]) - len(lines[i].lstrip()) > top and items
                item = re.sub(r"^\s*[-*]\s+", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and not re.match(r"^\s*[-*]\s+", lines[i]):
                    item += " " + lines[i].strip()
                    i += 1
                if nested:
                    items[-1][1].append(item)
                else:
                    items.append([item, []])
            out.append("<ul>" + "".join(
                f"<li>{inline_(t)}" + ("<ul>" + "".join(f"<li>{inline_(x)}</li>" for x in sub) + "</ul>" if sub else "") + "</li>"
                for t, sub in items) + "</ul>")
            continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip("> "))
                i += 1
            quote = inline(" ".join(q), base)
            lang = language(re.sub(r"<[^>]+>", "", quote))
            out.append(f'<blockquote lang="{lang}">{quote}</blockquote>' if lang else f"<blockquote>{mark_lang(quote)}</blockquote>")
            continue
        if not ln.strip():
            i += 1
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,4}\s|\||```|>|\s*[-*]\s)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline_(" ".join(para)) + "</p>")
    return "\n".join(out)


SORT_MARK = '<span aria-hidden="true">↕</span>'

SORT_JS = """<script>
document.querySelectorAll('table.sortable th[data-col]').forEach(function(th){
  th.querySelector('button.sort').addEventListener('click',function(){
    var t=th.closest('table'), c=+th.dataset.col, body=t.tBodies[0], rows=Array.from(body.rows);
    var asc=th.getAttribute('aria-sort')!=='ascending', num=th.dataset.type==='num';
    t.querySelectorAll('th[data-col]').forEach(function(h){h.setAttribute('aria-sort','none');});
    th.setAttribute('aria-sort',asc?'ascending':'descending');
    function key(r){var cell=r.cells[c], v=cell.dataset.sort!==undefined?cell.dataset.sort:cell.textContent.trim(); return num?(v===''?null:parseFloat(v)):v.toLowerCase();}
    rows.sort(function(a,b){var x=key(a), y=key(b);
      if(x===null||x==='') return (y===null||y==='')?0:1; if(y===null||y==='') return -1;  // blanks last either way
      return (x<y?-1:x>y?1:0)*(asc?1:-1);});
    rows.forEach(function(r){body.appendChild(r);});
  });
});
</script>"""

FILTER_JS = """<script>
(function(){
  var th=document.querySelector('th[data-filter]'); if(!th) return;
  var t=th.closest('table'), c=+th.dataset.col, btn=th.querySelector('.filter > button'), menu=th.querySelector('.menu');
  var boxes=Array.from(menu.querySelectorAll('input')), shown=document.getElementById('shown'), empty=document.getElementById('no-results');
  function apply(){
    var on=boxes.filter(function(b){return b.checked;}).map(function(b){return b.value;}), n=0, rows=t.tBodies[0].rows;
    for(var i=0;i<rows.length;i++){var ok=on.indexOf(rows[i].cells[c].dataset.status)>=0; rows[i].hidden=!ok; if(ok) n++;}
    th.classList.toggle('filtered', on.length<boxes.length);
    shown.textContent='Showing '+n+' of '+rows.length+' records'+(on.length<boxes.length&&on.length?' ('+on.join(', ')+')':'')+'.';
    empty.hidden=n!==0;
  }
  function close(){menu.hidden=true; btn.setAttribute('aria-expanded','false');}
  boxes.forEach(function(b){b.addEventListener('change',apply);});
  menu.querySelector('button.all').addEventListener('click',function(){boxes.forEach(function(b){b.checked=true;}); apply();});
  btn.addEventListener('click',function(e){e.stopPropagation(); menu.hidden=!menu.hidden; btn.setAttribute('aria-expanded',!menu.hidden);});
  menu.addEventListener('click',function(e){e.stopPropagation();});
  document.addEventListener('click',close);
  // Escape closes the menu and hands focus back to the button that opened it.
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!menu.hidden){close(); btn.focus();}});
  apply();
})();
</script>"""


INDEX_JS = r"""<script>
(function(){
  const q = document.getElementById('q'), holding = document.getElementById('holding');
  const subjects = document.querySelectorAll('#kind button');
  const catalogueStatus = document.getElementById('catalogue-status');
  const shown = document.getElementById('shown'), clear = document.getElementById('clear');
  const status = document.getElementById('copy-status');
  const table = document.querySelector('#catalogue table'), body = table.tBodies[0];
  const rows = Array.from(body.rows);
  const headers = table.querySelectorAll('th[data-sort-key]');
  const neutral = headers[0].querySelector('span').textContent;
  let kind = '', sort = 'date', dir = 'desc';

  // Keep a single, uncropped preview inside the thumbnail link. Its padding
  // bridges the gap so the pointer can move onto the image without closing it.
  const preview = document.createElement('span');
  preview.className = 'enlargement';
  let previewTimer, trigger;

  function dismiss(){
    clearTimeout(previewTimer);
    trigger = null;
    preview.remove();
  }

  function showPreview(link, keyboard){
    const thumb = link.querySelector('img');
    const rect = (keyboard ? link.closest('tr') : thumb).getBoundingClientRect();
    const left = thumb.getBoundingClientRect().right;
    const viewport = document.documentElement;
    const above = rect.top > viewport.clientHeight - rect.bottom;
    const space = above ? rect.top : viewport.clientHeight - rect.bottom;
    const maxHeight = Math.min(560, (keyboard ? space : viewport.clientHeight) - 32);
    const maxWidth = Math.min(440, viewport.clientWidth - left - 24);
    if (maxWidth < 100 || maxHeight < 100) return;

    const ratio = thumb.naturalWidth / thumb.naturalHeight || 0.75;
    const width = Math.min(maxWidth, maxHeight * ratio);
    const height = width / ratio;
    // On keyboard focus, leave the focused identification visible.
    const top = keyboard ? (above ? rect.top - height - 12 : rect.bottom + 12)
                         : (rect.top + rect.bottom - height) / 2;
    preview.style.top = Math.max(8, Math.min(top, viewport.clientHeight - height - 8)) + 'px';
    preview.style.left = left + 'px';

    const image = new Image();
    image.alt = '';
    image.style.width = Math.round(width) + 'px';
    image.style.height = Math.round(height) + 'px';
    // Show the cached thumbnail while the library serves the report-size image.
    const large = thumb.src.replace('/240,/', '/600,/');
    if (thumb.naturalWidth && large !== thumb.src) {
      image.src = thumb.src;
      const full = new Image();
      full.onload = () => { image.src = large; };
      full.src = large;
    } else {
      image.onerror = () => { if (image.parentNode === preview) dismiss(); };
      image.src = large;
    }
    preview.replaceChildren(image);
    link.append(preview);
  }

  function schedule(link, target){
    dismiss();
    trigger = target;
    previewTimer = setTimeout(() => showPreview(link, target !== link), 150);
  }

  for (const row of rows) {
    const link = row.querySelector('.thumb a'), report = row.querySelector('.report');
    link.addEventListener('pointerenter', event => {
      if (event.pointerType === 'mouse') schedule(link, link);
    });
    link.addEventListener('pointerleave', () => { if (trigger === link) dismiss(); });
    report.addEventListener('focus', () => {
      if (report.matches(':focus-visible')) schedule(link, report);
    });
    report.addEventListener('blur', () => { if (trigger === report) dismiss(); });
  }
  document.addEventListener('keydown', event => { if (event.key === 'Escape') dismiss(); });
  window.addEventListener('scroll', dismiss, {passive: true});
  window.addEventListener('resize', dismiss);

  // Include closed descriptions in searches, excluding controls and their labels.
  const searchText = new Map(rows.map(row => [row, Array.from(
    row.querySelectorAll('.report, summary span, .cat > b, .cat span, .fragment, time'), el => el.textContent
  ).concat(row.dataset.work).join(' ').toLowerCase()]));

  // Each disclosure owns the existing report rows, so details and links keep working.
  const views = document.getElementById('views');
  views.hidden = false;
  document.getElementById('browse').textContent = 'Browse by';
  const defaultView = 'date';
  let view = defaultView;
  const expanded = new Set();
  const alphabet = new Intl.Collator('en', {numeric:true, sensitivity:'base'});

  function groupRow(label, members){
    const row = document.createElement('tr');
    row.className = 'group';
    const cell = row.insertCell();
    cell.colSpan = 4;
    const updated = members.filter(r => r.dataset.status === 'updated').length;
    if (updated === members.length) row.dataset.status = 'updated';
    const button = document.createElement('button');
    button.type = 'button';
    const picture = document.createElement('span');
    picture.className = 'group-picture';
    picture.append(members[0].querySelector('.thumb img').cloneNode());
    const name = document.createElement('span');
    const title = document.createElement('b');
    title.textContent = label;
    name.append(title);
    if (view === 'work') {
      const places = new Set(members.map(r => r.dataset.holding));
      const place = document.createElement('small');
      place.textContent = places.size === 1 ? members[0].dataset.holding : places.size + ' holdings';
      name.append(place);
    }
    const count = document.createElement('span');
    count.className = 'count';
    count.textContent = members.length;
    const unit = document.createElement('span');
    unit.className = 'unit';
    unit.textContent = members.length === 1 ? ' fragment' : ' fragments';
    count.append(unit);
    if (updated) {
      const changes = document.createElement('small');
      changes.className = 'updated';
      changes.textContent = updated === members.length ? 'Catalogue updated' : updated + ' updated';
      count.append(changes);
    }
    button.append(picture, name, count);
    cell.append(button);

    function toggle(open){
      button.setAttribute('aria-expanded', open);
      for (const member of members) member.hidden = !open;
    }
    toggle(expanded.has(label));
    button.addEventListener('click', () => {
      if (expanded.has(label)) expanded.delete(label);
      else expanded.add(label);
      toggle(expanded.has(label));
      disableReset();
      status.textContent = 'Copy link';
      save(false);
    });
    picture.addEventListener('pointerenter', event => {
      if (event.pointerType === 'mouse') schedule(picture, picture);
    });
    picture.addEventListener('pointerleave', () => { if (trigger === picture) dismiss(); });
    return row;
  }

  function display(matches){
    const groups = new Map();
    for (const row of matches) {
      const key = row.dataset[view] || row.dataset.id;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(row);
    }
    // A single match or group can go directly to the individual fragments.
    const grouped = groups.size > 1 && (view === 'holding' || groups.size < matches.length);
    table.classList.toggle('grouped', grouped);
    table.classList.toggle('by-work', view === 'work');
    const output = [];
    const entries = Array.from(groups);
    if (grouped) {
      // Surface recurring works first. Holdings are a directory ordered by city.
      const label = row => row.dataset[view] || row.querySelector('.report').textContent;
      entries.sort(([,x],[,y]) => (view === 'work' && y.length - x.length)
        || alphabet.compare(label(x[0]), label(y[0])));
    }
    for (const [label, members] of entries) {
      const fold = grouped && (view === 'holding' || members.length > 1);
      if (fold) output.push(groupRow(label, members));
      for (const member of members) {
        member.classList.toggle('member', fold);
        output.push(member);
      }
    }
    body.replaceChildren(...output);
    for (const button of views.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', button.dataset.view === view);
    }
  }

  // Count subjects within the other filters, before narrowing to one.
  function filter(){
    dismiss();
    const query = q.value.toLowerCase(), mpo = query.match(/\bmpo(?:[\s-]*(\d+))?\b/);
    const words = (mpo ? query.replace(mpo[0], '') : query).split(/\s+/).filter(Boolean);
    const counts = {'': 0}, matches = [];
    for (const row of ordered) {
      const data = row.dataset, text = searchText.get(row);
      const match = (!holding.value || data.holding === holding.value)
        && (!catalogueStatus.value || data.status === catalogueStatus.value)
        && (!mpo || (mpo[1] ? data.id === 'MPO-' + Number(mpo[1]) : data.id.startsWith('MPO-')))
        && words.every(word => text.includes(word));
      if (match) {
        counts['']++;
        counts[data.kind] = (counts[data.kind] || 0) + 1;
      }
      if (match && (!kind || data.kind === kind)) {
        row.hidden = false;
        matches.push(row);
      }
    }
    for (const button of subjects) {
      const key = button.dataset.kind;
      button.setAttribute('aria-pressed', key === kind);
      button.querySelector('span').textContent = counts[key] || 0;
    }
    display(matches);
    const n = counts[kind] || 0;
    shown.textContent = 'Showing ' + n + ' of ' + rows.length + ' fragments.';
    document.getElementById('no-results').hidden = n !== 0;
    disableReset();
    status.textContent = 'Copy link';
  }

  function disableReset(){
    clear.disabled = !q.value && !kind && !holding.value && !catalogueStatus.value
      && view === defaultView && !expanded.size && sort === 'date' && dir === 'desc';
  }

  let ordered;
  function order(){
    const asc = dir === 'asc';
    for (const header of headers) {
      const active = header.dataset.sortKey === sort;
      header.setAttribute('aria-sort', active ? (asc ? 'ascending' : 'descending') : 'none');
      header.querySelector('span').textContent = active ? (asc ? '↑' : '↓') : neutral;
    }
    // Always start from publication order so tied dates survive sharing and Back.
    const key = row => sort === 'date'
      ? row.querySelector('.date').dataset.sort
      : row.querySelector('.shelf').textContent.toLowerCase();
    ordered = rows.slice().sort((a, b) => {
      const x = key(a), y = key(b);
      return (x < y ? -1 : x > y ? 1 : 0) * (asc ? 1 : -1);
    });
  }

  function viewURL(){
    const url = new URL(location.href);
    const customSort = sort !== 'date' || dir !== 'desc';
    const state = {view: view === defaultView ? '' : view, q: q.value, holding: holding.value, kind, status: catalogueStatus.value,
                   sort: customSort ? sort : '', dir: customSort ? dir : ''};
    for (const [key, value] of Object.entries(state)) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    url.searchParams.delete('open');
    for (const label of expanded) url.searchParams.append('open', label);
    if (!url.hash && url.search) url.hash = 'catalogue';
    return url.href;
  }

  // Filter immediately, but avoid hitting browser history limits on rapid input.
  let searchTimer;
  function save(replace){
    clearTimeout(searchTimer);
    const href = viewURL();
    if (href === location.href) return;
    try {
      if (replace) history.replaceState(null, '', href);
      else history.pushState(null, '', href);
    } catch (error) {
      // The copy button still has the current view if the browser refuses a write.
      if (error.name !== 'SecurityError') throw error;
    }
  }

  function update(){
    filter();
    save(false);
  }

  function restore(){
    clearTimeout(searchTimer);
    const params = new URLSearchParams(location.search);
    const requestedView = params.get('view');
    view = ['work', 'holding'].includes(requestedView) ? requestedView : defaultView;
    expanded.clear();
    for (const label of params.getAll('open')) expanded.add(label);
    q.value = params.get('q') || '';
    holding.value = params.get('holding') || '';
    if (holding.selectedIndex < 0) holding.value = '';
    catalogueStatus.value = params.get('status') || '';
    if (catalogueStatus.selectedIndex < 0) catalogueStatus.value = '';
    kind = Array.from(subjects).some(b => b.dataset.kind === params.get('kind')) ? params.get('kind') : '';
    sort = params.get('sort') === 'fragment' ? 'fragment' : 'date';
    dir = params.get('dir') === 'asc' ? 'asc' : 'desc';
    order();
    filter();
  }

  for (const button of views.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      if (view === button.dataset.view) return;
      view = button.dataset.view;
      expanded.clear();
      sort = 'date';
      dir = 'desc';
      order();
      update();
    });
  }
  q.addEventListener('input', () => {
    filter();
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => save(true), 350);
  });
  q.addEventListener('change', () => save(true));
  holding.addEventListener('change', update);
  catalogueStatus.addEventListener('change', update);
  for (const button of subjects) {
    button.addEventListener('click', () => { kind = button.dataset.kind; update(); });
  }
  for (const header of headers) {
    header.querySelector('button').addEventListener('click', () => {
      dir = sort === header.dataset.sortKey && dir === 'asc' ? 'desc' : 'asc';
      sort = header.dataset.sortKey;
      order();
      update();
    });
  }
  clear.addEventListener('click', () => {
    q.value = holding.value = catalogueStatus.value = kind = '';
    expanded.clear();
    view = defaultView;
    sort = 'date';
    dir = 'desc';
    order();
    update();
    q.focus();
  });
  document.getElementById('copy').addEventListener('click', async () => {
    const href = viewURL();
    try {
      await navigator.clipboard.writeText(href);
      if (href === viewURL()) status.textContent = 'Link copied';
    } catch {
      window.prompt('Copy this link to the current view', href);
    }
  });
  window.addEventListener('popstate', restore);
  restore();
})();
</script>"""


# The site's grouping of identifications by subject (`kind` in the ledger), shown most numerous first.
KINDS = {"theology": "Bible, theology and saints' lives", "law": "Law", "science": "Medicine and science",
         "arts": "Philosophy, grammar and literature", "liturgy": "Liturgy", "document": "Archival documents"}


def options(counts):
    return "".join(f'<option value="{html.escape(k)}">{html.escape(k)} ({n})</option>'
                   for k, n in counts)


def publishable(row):
    # `known_from` marks an identification the scholarship had already published for this fragment:
    # recorded in the ledger, kept off the site and out of its count.
    return row["status"] == "identified" and row["confidence"] == "high" and not row.get("known_from")


GENRE_BOOST = ("law", "decret", "canon", "gloss", "commentar", "sermon", "homil", "postil", "bible", "genesis",
               "psalm", "epist", "lexic", "etymolog", "vocabul", "grammar", "summa", "sentent", "breviar", "missal",
               "legend", "saint", "life of", "medic", "physic", "logic", "philosoph", "aristot")


def priority(row):
    """Rough 'was this text ever printed and is there enough of it to read' score, 0-100."""
    import math
    cents = [int(c) for c in re.findall(r"(\d+)th", row.get("century", ""))]
    c = max(cents) if cents else 0
    area = float(row.get("area_mm2") or 0)
    s = 0.0
    s += 35 * (1 if row.get("language") == "Latin" else 0.25)
    s += 30 * min(1.0, math.log10(max(area, 100)) / 5)          # 1 dm² leaf ≈ 0.8, a strip ≈ 0.55
    s += 25 * ({13: 0.8, 14: 1.0, 15: 1.0, 16: 0.9}.get(c, 0.5 if c else 0.4))
    title = (row.get("title", "") + " " + row.get("notes", "")).lower()
    s += 10 * (1 if any(k in title for k in GENRE_BOOST) else 0)
    return round(s)


def build_burndown(done):
    import csv
    sweeps = sorted((ROOT / "data").glob("unidentified-*.csv"))
    src = sweeps[-1]
    rows = [r for r in csv.DictReader(src.open()) if r.get("scope", "title") in ("title", "generic")]
    # A worked record that a later sweep no longer finds (the catalogue has since retitled it) stays listed.
    listed = {r["fragmentarium_id"] for r in rows}
    for older in reversed(sweeps[:-1]):
        for r in csv.DictReader(older.open()):
            if r["fragmentarium_id"] in done and r["fragmentarium_id"] not in listed:
                rows.append(r)
                listed.add(r["fragmentarium_id"])
    # Worked records no sweep found (catalogued by type alone, e.g. "Deed") are listed from the ledger.
    extra = 0
    for fid, d in done.items():
        if fid not in listed:
            dims = re.findall(r"\d+", d.get("dimensions", ""))
            rows.append({"fragmentarium_id": fid, "url": d["record"], "shelfmark": d["shelfmark"],
                         "title": d["catalogue_title"], "century": "", "language": "",
                         "dimensions_mm": d.get("dimensions", ""),
                         "area_mm2": int(dims[0]) * int(dims[1]) if len(dims) >= 2 else ""})
            listed.add(fid)
            extra += 1
    for r in rows:
        r["priority"] = priority(r)
    rows.sort(key=lambda r: (-r["priority"], r["fragmentarium_id"]))
    n_done = sum(1 for r in rows if r["fragmentarium_id"] in done)
    statuses = {"identified": "Identified", "partial": "Partial", "examined": "Examined", "open": "Open"}
    counts = {key: 0 for key in statuses}
    trs = []
    for r in rows:
        fid = r["fragmentarium_id"]
        d = done.get(fid)
        if d and publishable(d):
            st, key = f'<a href="{fid}.html">Identified</a>', "identified"
        elif d and d.get("known_from"):
            st, key = 'Examined; already identified in the literature', "examined"
        elif d and d["status"] == "partial":
            st, key = 'Partial', "partial"
        elif d:
            st, key = 'Examined; not identified', "examined"
        else:
            st, key = '<span style="color:var(--muted)">Open</span>', "open"
        counts[key] += 1
        century = re.search(r"(\d+)(?:st|nd|rd|th)", r.get("century", ""))
        trs.append("<tr>"
                   f'<td><a href="{r["url"]}">{fid}</a></td>'
                   f'<td>{html.escape(r["shelfmark"])}<br><span class="where">{html.escape(r["title"][:110])}</span></td>'
                   f'<td data-sort="{century.group(1) if century else ""}">{html.escape(r["century"])}</td><td>{html.escape(r["language"])}</td>'
                   f'<td data-sort="{r.get("area_mm2") or ""}">{html.escape(r["dimensions_mm"][:24])}</td><td>{r["priority"]}</td>'
                   f'<td data-status="{key}" data-sort="{list(statuses).index(key)}">{st}</td></tr>')
    sortable = lambda col, label, kind="": (f'<th data-col="{col}" aria-sort="none"{f" data-type=\"{kind}\"" if kind else ""}>'
                                            f'<button class="sort" type="button">{label} {SORT_MARK}</button>')
    menu = "".join(f'<label><input type="checkbox" value="{key}" checked> {name}<span class="count">{counts[key]}</span></label>'
                   for key, name in statuses.items())
    head = ("<thead><tr>" + sortable(0, "ID") + "</th>" + sortable(1, "Fragment · catalogue title") + "</th>"
            + sortable(2, "Century", "num") + "</th>" + sortable(3, "Lang.") + "</th>"
            + sortable(4, "Size (mm)", "num") + "</th>"
            + '<th data-col="5" aria-sort="descending" data-type="num"><button class="sort" type="button">Priority ' + SORT_MARK + '</button></th>'
            + sortable(6, "Status", "num").replace("<th ", "<th data-filter ")
            + '<span class="filter"><button type="button" aria-haspopup="true" aria-expanded="false" aria-label="Filter by status">▾</button>'
            f'<div class="menu" hidden>{menu}<button class="all" type="button">Show all</button></div></span></th></tr></thead>')
    body = ("<h1>Research progress</h1>"
            f'<p class="lede">All {len(rows) - extra} Fragmentarium records whose title or summary says “unidentified”, “unknown” or the same in another language, '
            f'or whose title names only a kind of text (“Legal text”, “Sermones”, “Commentary on the Psalms”) (catalogue as of '
            f'{src.name[13:23]}), and {extra} researched records catalogued only by type, ranked by a rough priority: Latin, large, 13th to 16th century, and a genre that was '
            f'likely printed score highest, because those are the ones a search can settle. {n_done} researched so far. '
            f'Size sorts by area. Liturgical and biblical books (“Missal”, “Antiphonal”) are not listed. '
            f'<a href="index.html">Back to results</a>.</p>'
            '<p class="shown" id="shown" role="status"></p>'
            '<div class="scroll menus" role="region" aria-label="Records" tabindex="0"><table class="idx sortable burndown">' + head + "<tbody>"
            + "".join(trs) + '</tbody></table><p class="empty" id="no-results" hidden>No records match this filter. Choose a status or show all.</p></div>'
            + SORT_JS + FILTER_JS)
    (DOCS / "burndown.html").write_text(page("Research progress · Fragmentarium", body))
    return len(rows), n_done


SCHOLARSHIP_STYLE = """
.scholarship { margin-top:22px; border-top:1px solid var(--rule); max-width:84ch; overflow-wrap:anywhere; }
.scholarship h2 { font-size:20px; margin:14px 0 4px; }
.scholarship p { margin:4px 0; }
.scholarship p:last-child { font-size:16px; }
.scholarship .entry { display:block; }
.scholarship small { display:block; color:var(--muted); font-size:14px; margin-top:5px; }
"""

SCHOLARSHIP_HEADINGS = {
    "reference": "Work and sources",
    "qualified": "Attribution and scope",
    "open": "Open question",
    "document": "Archival record",
}


def scholarship_by_id(entries):
    """A work may recur in either collection. Never guess from a title or shelfmark."""
    by_id = {}
    for entry in entries:
        for key in entry["ids"]:
            if key in by_id:
                raise ValueError(f"Duplicate scholarship entry for {key}")
            by_id[key] = entry
    return by_id


def scholarship(entry):
    heading = SCHOLARSHIP_HEADINGS[entry["status"]]
    title = html.escape(entry["title"], quote=False)
    lang = language(entry["title"])
    if lang and entry["status"] != "document":
        title = f'<i lang="{lang}">{title}</i>'
    checked = datetime.date.fromisoformat(entry["checked"])
    author = html.escape(entry.get("author", ""), quote=False)
    name = f"{author}, " if author else ""
    note = " " + prose_lang(html.escape(entry["note"], quote=False)) if entry.get("note") else ""
    refs = []
    for source in entry["sources"]:
        ref = html.escape(source["label"], quote=False)
        if "url" in source:
            target = urlsplit(source["url"])
            if target.scheme not in {"https", "http"} or not target.hostname or target.username:
                raise ValueError(f"Invalid scholarship URL for {entry['title']}")
            url = html.escape(source["url"])
            ref = (f'<a href="{url}" target="_blank" rel="noopener noreferrer" '
                   f'aria-label="{html.escape(source["label"])} (opens in a new tab)">{ref}</a>')
        refs.append(ref)
    return (f'<section class="scholarship" aria-labelledby="work-sources">'
            f'<h2 id="work-sources">{heading}</h2>'
            f'<p><span class="entry">{name}{title}</span>{note}</p>'
            f'<p>{" · ".join(refs)}<small>Bibliographic review '
            f'<time datetime="{checked}">{checked.day} {checked:%B %Y}</time></small></p></section>')


def record_fields(r, summary="Fields for the Fragmentarium record"):
    """The row's `fragmentarium` block (fields for the Fragmentarium record and description), collapsed at the foot of the page."""
    f = r.get("fragmentarium")
    if not f:
        return ""
    def row(label, value):
        return f"<tr><th>{label}</th><td>{prose_lang(html.escape(value, quote=False))}</td></tr>" if value else ""
    out = (row("Title", f.get("title")) + row("Subtitle", f.get("subtitle"))
           + row("Persons", "; ".join(f"{p['role']}: {p['name']}" for p in f.get("persons", [])))
           + row("Liturgica", f.get("liturgica")) + row("Tags", "; ".join(f.get("tags", [])))
           + row("Dated", f.get("dated")) + row("Places", "; ".join(f.get("places", []))))
    for n, it in enumerate(f.get("content", []), 1):
        out += f'<tr class="item"><th colspan="2">{f"Content item {n}" if len(f["content"]) > 1 else "Content item"}</th></tr>'
        out += "".join(row(k, it.get(v)) for k, v in (("Locus", "locus"), ("Text language", "text_language"), ("Title", "title"),
                                                      ("Persons", "persons"), ("Content description", "description"), ("Remarks", "remarks")))
    bib = f.get("bibliography", [])
    if bib:
        out += ('<tr class="item"><th colspan="2">Bibliography</th></tr>'
                + "".join(f'<tr><td colspan="2">{html.escape(b)}</td></tr>' for b in bib))
    return (f'<details><summary>{html.escape(summary)}</summary><article>'
            f'<div class="scroll" role="group" aria-label="{html.escape(summary)}" tabindex="0"><table>{out}</table></div></article></details>')


def mpo_rows(catalogue):
    """Keep MPO metadata in its own ledger. Both sources use the same report template."""
    for r in catalogue["matches"]:
        yield dict(r, institution=r.get("institution", catalogue["institution"]), record=r["viewer"],
                   shelfmark=r["host"], catalogue_title=r["catalogue"],
                   catalogue_url=catalogue["catalogue"])


def discoveries(published):
    """Show up to three published reports in editorial order."""
    picks = json.loads((ROOT / "data/discoveries.json").read_text())
    by_id = {row["id"]: row for row in published}
    links = []
    for key, pick in picks.items():
        if key not in by_id:
            continue
        row = by_id[key]
        city = row["institution"].split(",")[0]
        date = datetime.date.fromisoformat(row["identified_on"])
        links.append(
            f'<a class="discovery" href="{row["id"]}.html">'
            f'<img src="{html.escape(row["thumbnail"])}" alt="">'
            f'<span><small>{html.escape(city)} · <time datetime="{date}">{date.day} {calendar.month_abbr[date.month]} {date.year}</time></small>'
            f'<strong>{html.escape(pick["title"])}</strong>'
            f'<span class="description">{html.escape(pick["summary"])}</span></span></a>'
        )
        if len(links) == 3:
            break
    if not links:
        return ""
    return ('<section id="recent" aria-labelledby="selected"><div class="section-head">'
            '<h2 id="selected">Selected discoveries</h2><a href="#catalogue">Skip to catalogue ↓</a></div>'
            '<div class="discoveries">' + "".join(links) + '</div></section>')


def subject_buttons(kinds):
    counts = [("", sum(kinds.values()))] + kinds.most_common()
    return "".join(
        f'<button type="button" data-kind="{key}" aria-pressed="{"false" if key else "true"}">'
        f'{html.escape(KINDS[key].replace(" and ", " & ")) if key else "All subjects"} <span>{count}</span></button>'
        for key, count in counts
    )


# Consolidate only reviewed variants of the same work, never a generic book type.
WORK_TITLES = {
    "Nicolaus de Lyra, Postilla litteralis super Bibliam": "Nicholas of Lyra, Postilla litteralis super Bibliam",
    "Nicholas of Lyra, Postilla litteralis": "Nicholas of Lyra, Postilla litteralis super Bibliam",
    "Nicholas of Lyra, Postilla litteralis super Psalmos": "Nicholas of Lyra, Postilla litteralis super Bibliam",
    "Ludolph of Saxony, Vita Iesu Christi": "Ludolph of Saxony, Vita Christi",
}


def work_title(row):
    if row.get("passage_of"):
        return row["passage_of"]
    title = row["fragmentarium"].get("title", "")
    if row["kind"] == "liturgy":
        return ""
    return WORK_TITLES.get(title, title)


def index_identification(row):
    """Emphasize an exact work title without inferring authors or dropping qualifications."""
    text = row["identification"]
    title = row.get("passage_of") or row["fragmentarium"].get("title")
    if title and title == work_title(row) and text.startswith(title + ", "):
        return (f'<span class="prefix"><b>{prose_lang(html.escape(title, quote=False))}</b>, </span>'
                + prose_lang(html.escape(text[len(title) + 2:], quote=False)))
    if title and (text == title or text.startswith(title + ", ")):
        return (f'<b>{prose_lang(html.escape(title, quote=False))}</b>'
                + prose_lang(html.escape(text[len(title):], quote=False)))
    return prose_lang(html.escape(text, quote=False))


def catalogue_change(update, record_url):
    """Keep the original description alongside the public title as observed."""
    if not update:
        return ""
    checked = f'Source checked {html.escape(update["checked_on"])}'
    # An MPO release or a separate catalogue description may differ from the viewer link.
    if update["url"] != record_url:
        checked = (f'<a href="{html.escape(update["url"])}" target="_blank" rel="noopener noreferrer" '
                   f'aria-label="{checked} (opens in a new tab)">{checked}</a>')
    note = f'<br>{html.escape(update["note"])}' if update.get("note") else ""
    return (f'<div class="change"><b>{checked}</b> · '
            f'<span>{html.escape(update["title"])}</span>{note}</div>')


def passage_pair(pair):
    """The same words on the fragment and in the source, side by side."""
    def side(s):
        link = html.escape(s["link"])
        name = html.escape(s["caption"].replace("*", ""))
        # The picture repeats the caption link. Keep it out of the tab order and accessibility tree.
        return (f'<figure><a href="{link}" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">'
                f'<img src="{html.escape(s["image"])}" alt="" loading="lazy"></a>'
                f'<figcaption><a href="{link}" target="_blank" rel="noopener noreferrer" title="Opens in a new tab" '
                f'aria-label="{name} (opens in a new tab)">{inline(s["caption"])}</a><br>'
                f'<q lang="{s.get("language", pair["language"])}">{html.escape(s["words"], quote=False)}</q></figcaption></figure>')
    return f'<div class="pair">{side(pair["leaf"])}{side(pair["source"])}</div>'


def catalogue_table(published, updates, *, passages=False):
    """Build each table and its controls from the same set of reports."""
    updated_count = sum(r["id"] in updates for r in published)
    holdings = Counter(r["institution"] for r in published).most_common()
    kinds = Counter(r["kind"] for r in published)
    rows = []
    for r in published:
        page_languages(r)
        update = updates.get(r["id"])
        status = "updated" if update else "unrecorded"
        label = '<small class="updated">Catalogue updated</small>' if update else ''
        original = "Originally catalogued as" if update else "Catalogued as"
        rows.append(
            f'<tr data-holding="{html.escape(r["institution"])}" data-kind="{r["kind"]}" data-work="{html.escape(work_title(r))}" data-status="{status}" data-id="{r["id"]}">'
            # The picture repeats the adjacent report link. Keep it out of the tab order and accessibility tree.
            f'<td class="thumb"><a href="{r["id"]}.html" tabindex="-1" aria-hidden="true"><img src="{html.escape(r["thumbnail"])}" alt="" loading="lazy"></a></td>'
            f'<td class="identification"><a class="report" href="{r["id"]}.html">{index_identification(r)}</a>'
            f'<details><summary aria-label="Details · {html.escape(KINDS[r["kind"]])} for {r["id"]}">Details <span>· {html.escape(KINDS[r["kind"]])}</span></summary>'
            f'<div class="cat"><b>{original}</b> <span>{html.escape(r["catalogue_title"])}, {html.escape(r["catalogue_date"])}</span>'
            f'{catalogue_change(update, r["record"])}</div></details></td>'
            f'<td class="fragment"><a class="shelf" href="{r["id"]}.html">{html.escape(r["shelfmark"])}</a>'
            f'<span class="where">{html.escape(r["institution"])} · '
            f'<a class="source" target="_blank" rel="noopener noreferrer" aria-label="{r["id"]} (opens in a new tab)" '
            f'title="Open record in a new tab" href="{html.escape(r["record"])}">{r["id"]}</a></span></td>'
            f'<td class="date" data-sort="{r["identified_on"]}"><span>Identified </span><time datetime="{r["identified_on"]}">{r["identified_on"]}</time>{label}</td>'
            '</tr>'
        )
    page_languages()
    page_heading = "Passage" if passages else "Identification"
    return (
        '<section id="catalogue" aria-labelledby="browse"><div class="section-head">'
        '<h2 id="browse">Browse</h2>'
        '<div id="views" role="group" aria-label="Browse by" hidden>'
        '<button type="button" data-view="date">Date identified</button>'
        '<button type="button" data-view="work">Work</button>'
        '<button type="button" data-view="holding">Holding</button></div>'
        '<button type="button" id="copy" class="action"><span class="copy-status" role="status" id="copy-status">Copy link</span></button></div>'
        f'<div id="kind" role="group" aria-label="Subject">{subject_buttons(kinds)}</div>'
        '<div class="controls"><input id="q" type="search" autocomplete="off" placeholder="Search ID, shelfmark, author, work" aria-label="Search">'
        f'<select id="holding" autocomplete="off" aria-label="Holding"><option value="">All holdings</option>{options(holdings)}</select>'
        '<select id="catalogue-status" autocomplete="off" aria-label="Catalogue status">'
        '<option value="">All catalogue statuses</option>'
        f'<option value="updated">Catalogue updated ({updated_count})</option>'
        f'<option value="unrecorded">No update recorded ({len(published) - updated_count})</option></select>'
        '<p class="shown" id="shown" role="status"></p>'
        '<button type="button" class="action" id="clear">Reset</button></div>'
        '<div class="scroll" role="region" aria-label="Identifications" tabindex="0">'
        '<table class="idx sortable"><thead><tr><td class="thumb"></td>'
        f'<th scope="col">{page_heading}</th>'
        f'<th data-sort-key="fragment" aria-sort="none"><button class="sort" type="button">Fragment {SORT_MARK}</button></th>'
        f'<th data-sort-key="date" aria-sort="descending"><button class="sort" type="button">Date identified {SORT_MARK}</button></th></tr></thead><tbody>'
        + "".join(rows)
        + '</tbody></table></div><p class="empty" id="no-results" hidden>No fragments match these filters. Change your search or reset the filters.</p></section>'
        + INDEX_JS
    )


def build():
    data = json.loads((ROOT / "data" / "fragments.json").read_text())
    mpo = json.loads((ROOT / "data" / "mpo.json").read_text())
    published = [r for r in data if publishable(r)]
    published.extend(r for r in mpo_rows(mpo) if publishable(r))
    ordered = sorted(published, key=lambda r: (r["identified_on"], -r["order"]), reverse=True)
    published_ids = {r["id"] for r in published}
    scholarship_entries = scholarship_by_id(json.loads((ROOT / "data" / "scholarship.json").read_text()))
    updates = json.loads((ROOT / "data/catalogue-updates.json").read_text())
    missing = published_ids - scholarship_entries.keys()
    if missing:
        raise ValueError("Missing entries in data/scholarship.json for " + ", ".join(sorted(missing)))
    # Remove obsolete current reports, including results later withdrawn. Historical runs stay intact.
    for path in (*DOCS.glob("F-*.html"), *DOCS.glob("MPO-*.html")):
        if path.stem not in published_ids:
            path.unlink()
    (DOCS / "review.html").unlink(missing_ok=True)
    main = [r for r in ordered if not r.get("passage_of")]
    passages = [r for r in ordered if r.get("passage_of")]
    passage_link = (f' · <a href="passages.html">Passage identifications ({len(passages)})</a>'
                    if passages else "")
    body = (
        "<h1>Fragmentarium: identifying the unidentified</h1>"
        f'<p class="lede">{len(main)} identifications of medieval manuscript fragments from '
        f'<a href="https://fragmentarium.ms/">Fragmentarium</a> and the Swedish National Archives’ <a href="{mpo["catalogue"]}">MPO catalogue</a>. '
        f'Each report presents the evidence for an AI identification. '
        f'<a href="{REPO}/blob/main/METHOD.md">Method</a>{passage_link}.</p>'
        f'{discoveries(main)}'
        + catalogue_table(main, updates)
    )
    total_mpo = len(mpo["matches"]) + len(mpo["unresolved"])
    foot = (f'<p class="credit">{len(data) + total_mpo} fragments examined across both catalogues. '
            'Dates record the original identification. '
            '<a href="burndown.html">Fragmentarium research progress</a> · '
            f'<a href="{REPO}/blob/main/data/fragments.json">Fragmentarium ledger</a> · '
            f'<a href="{REPO}/blob/main/data/mpo.json">MPO ledger</a>.</p>')
    (DOCS / "index.html").write_text(page("Fragmentarium: identifying the unidentified", body, foot=foot, extra_style=INDEX_STYLE,
                                          image_credit="Images are served by the holding libraries through IIIF."))
    if passages:
        intro = ('<h1>Passage identifications</h1>'
                 f'<p class="lede">The catalogue already names the work for each of these {len(passages)} fragments. '
                 'The reports locate the surviving text within the work and show the evidence for each match.</p>')
        (DOCS / "passages.html").write_text(page(
            "Passage identifications · Fragmentarium", intro + catalogue_table(passages, updates, passages=True),
            crumbs='<nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Main catalogue</a></nav>',
            extra_style=INDEX_STYLE, image_credit="Images are served by the holding libraries through IIIF."))
    else:
        (DOCS / "passages.html").unlink(missing_ok=True)
    for r in ordered:
        md = (ROOT / "fragments" / r["id"] / "README.md").read_text()
        page_languages(r)
        alt = html.escape(f"Fragment {r['shelfmark']}, {r['institution']}")
        is_mpo = "mpo" in r
        credit = "Photographs hosted by Riksarkivet." if is_mpo else None
        fields = "Proposed catalogue fields" if is_mpo else "Fields for the Fragmentarium record"
        catalogue_label = "MPO catalogue" if is_mpo else "Fragmentarium record"
        catalogue_url = html.escape(r.get("catalogue_url", r["record"]))
        verify_label = r.get("verify_label", "Outside record" if r.get("document") else "Matching edition passage")
        back = ('<a href="index.html">Main catalogue</a> · <a href="passages.html">Passage identifications</a>'
                if r.get("passage_of") else '<a href="index.html">All identifications</a>')
        crumbs = (f'<nav class="crumbs" aria-label="Breadcrumb">{back} · '
                  f'<a href="{catalogue_url}">{catalogue_label}</a> · '
                  f'<a href="{REPO}/tree/main/fragments/{r["id"]}">folder on GitHub</a></nav>')
        title = (
            f"<h1>{html.escape(r['shelfmark'])} <span style='font-size:.6em;color:var(--muted)'>({r['id']})</span></h1>"
            f'<p class="lede">{html.escape(r["institution"])} · catalogued as {html.escape(r["catalogue_title"])}, {html.escape(r["catalogue_date"])}</p>'
        )
        full = f"<p><b>{prose_lang(html.escape(r['identification'], quote=False))}</b></p>"
        note = f'<p>{html.escape(r["note"])}</p>'
        # A document with no outside record keeps the catalogue record as `verify`; it has no edition link.
        # An archival document's `verify` is a record of the act (edition, regest, register), not a passage.
        links = (
            (f'<p><a href="{html.escape(r["verify"])}">{html.escape(verify_label)}</a> · '
             if r["verify"] != r["record"] else "<p>")
            + f'<a href="{html.escape(r["record"])}">Manuscript images</a></p>'
        )
        date_label = "Passage identified" if r.get("passage_of") else "Identified"
        dated = f'<p class="where">{date_label} <time datetime="{r["identified_on"]}">{r["identified_on"]}</time>.</p>'
        picture = f'<p><img src="{html.escape(r["thumbnail"].replace("/240,/", "/600,/"))}" alt="{alt}" style="max-width:100%;border:1px solid var(--rule)"></p>'
        pair = r.get("passages")
        if pair:
            picture = picture.replace("<img ", '<img loading="lazy" ')
            # A short title or summary leads only where the row's own is long; what it replaces opens the details.
            short = f'<p><b>{mark_lang(inline(pair["title"]))}</b></p>' if "title" in pair else full
            summary = f'<p>{mark_lang(inline(pair["summary"]))}</p>' if "summary" in pair else note
            head = title + short + summary + passage_pair(pair) + dated
            lead = (full if "title" in pair else "") + (note if "summary" in pair else "") + links + picture
        else:
            head, lead = title + full + note + links + dated + picture, ""
        comparison = ("<details><summary>Readings and comparison details</summary>" + lead
                      + "<article>" + md_to_html(md, f"fragments/{r['id']}") + "</article></details>")
        body = head + comparison + scholarship(scholarship_entries[r["id"]]) + record_fields(r, fields)
        (DOCS / f"{r['id']}.html").write_text(page(
            f"{r['shelfmark']} · {r['id']}", body, crumbs, image_credit=credit,
            extra_style=SCHOLARSHIP_STYLE + (PAIR_STYLE if pair else "")))
    page_languages()
    build_burndown({r["id"]: r for r in data})
    (DOCS / ".nojekyll").write_text("")
    return published


if __name__ == "__main__":
    d = build()
    passages = sum(bool(r.get("passage_of")) for r in d)
    print(f"built {len(d) - passages} main reports and {passages} passage reports in {DOCS}")
