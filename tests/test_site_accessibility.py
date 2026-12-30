"""Every generated page keeps its landmarks, skip link and language markup."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted((ROOT / "docs").glob("*.html"))


def site():
    spec = importlib.util.spec_from_file_location("build_site", ROOT / "docs" / "_build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pages_have_language_one_main_landmark_and_a_skip_link():
    assert len(PAGES) > 200
    for path in PAGES:
        text = path.read_text()
        assert '<html lang="en">' in text, path.name
        assert text.count('<main id="main">') == 1 and text.count("</main>") == 1, path.name
        assert '<body><a class="skip" href="#main">Skip to content</a>' in text, path.name
        assert text.count("<footer>") == 1, path.name
        for image in re.findall(r"<img\b[^>]*>", text):
            assert " alt=" in image, (path.name, image)
        assert "<th></th>" not in text, path.name


def test_fragment_pictures_are_named_and_index_thumbnails_are_decorative():
    index = (ROOT / "docs" / "index.html").read_text()
    thumbnails = re.findall(r'<td class="thumb"><a [^>]*>(<img\b[^>]*>)', index)
    assert thumbnails and all(' alt=""' in image for image in thumbnails)
    assert 'tabindex="-1" aria-hidden="true"><img' in index
    for path in PAGES:
        if path.name.startswith(("F-", "MPO-")):
            text = path.read_text()
            # A passage crop repeats its caption link, so it is decorative inside a hidden link.
            text = re.sub(r'<a [^>]*tabindex="-1" aria-hidden="true"><img [^>]*alt=""[^>]*></a>', "", text)
            pictures = re.findall(r'<img\b[^>]* alt="([^"]*)"', text)
            assert pictures and all(alt.startswith("Fragment ") for alt in pictures), path.name


def test_filters_announce_their_result():
    for name in ("index.html", "passages.html", "burndown.html"):
        text = (ROOT / "docs" / name).read_text()
        assert '<p class="shown" id="shown" role="status">' in text
        assert '<p class="empty" id="no-results" hidden>' in text
        assert "↕" not in re.sub(r'<span aria-hidden="true">↕</span>', "", text)


def test_language_is_tagged_only_where_the_words_settle_it():
    s = site()
    assert s.language("Terribilis est locus iste") == "la"
    assert s.language("d(omi)n(u)s dixit ad me") == "la"
    assert s.language("Wir Rudolff der Ander von Gottes genaden Erwölter Römischer Kaiser") == "de"
    assert s.language("Die Handschriften der Stiftsbibliothek") == "de"
    for other in ("The Golden Legend", "Les manuscrits de la bibliothèque", "hi is in ghegaen", "item", "recto"):
        assert s.language(other) is None, other
    s.page_languages({"fragmentarium": {"content": [{"text_language": "Italian"}]}})
    assert s.language("non a ne") is None
    s.page_languages({"fragmentarium": {"content": [{"text_language": "Dutch"}]}})
    assert s.language("ende die heren van den lande") is None
    s.page_languages()
    marked = s.mark_lang('The antiphon <i>Terribilis est locus iste</i> follows "the same hand" and <code>Deus qui</code>.')
    assert '<i lang="la">Terribilis est locus iste</i>' in marked
    assert marked.count("lang=") == 1
    # A one-letter quotation does not shift the pairing of the quotation after it, and a quotation may wrap a tag.
    assert '"<span lang="la">Haec dicit Dominus Deus</span>"' in s.mark_lang('reads "R" where the print has "Haec dicit Dominus Deus"')
    assert s.mark_lang('the cue "<i>Tu autem</i> domine miserere nobis" closes') == (
        'the cue "<i lang="la">Tu autem</i> <span lang="la">domine miserere nobis</span>" closes')
    assert "lang=" not in s.mark_lang("The incipit and explicit fit, and the Genesis incipit is disputed.")


def test_editors_notes_inside_a_reading_are_english():
    s = site()
    assert s.mark_notes('<span lang="la">domine [red initial] miserere</span>') == (
        '<span lang="la">domine [<span lang="en">red initial</span>] miserere</span>')
    assert s.mark_notes('<i lang="la">vale [cum, above the line]</i>') == (
        '<i lang="la">vale [cum, <span lang="en">above the line</span>]</i>')
    for latin in ('<span lang="la">[for]matur (red)emptor [in mon]/tem</span>', "<p>[red initial]</p>"):
        assert s.mark_notes(latin) == latin
