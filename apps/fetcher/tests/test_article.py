"""The words of a page, in order, and nothing of what stands around them."""

import time

import pytest

from fetcher.address import Refused
from fetcher.article import article

LONG = "Une fraction partage un tout en parts égales. " * 8


def lines(page: str, charset: str | None = "utf-8") -> list[str]:
    return article(page.encode(), charset).split("\n")


def body(inside: str) -> list[str]:
    """What comes after the title."""
    return lines(f"<title>T</title><main>{inside}<p>{LONG}</p></main>")[1:-1]


PAGE = f"""<!doctype html><html><head><title>Fractions | École des Tilleuls</title>
<style>p {{ color: red }}</style><script>var a = "<p>Script</p>"</script></head><body>
<header><a href="/">Accueil</a> Bandeau</header><nav><ul><li><a href="/m">Menu</a></li></ul></nav>
<main><h1>Partager un gâteau</h1><p>Léa coupe un <b>gâteau</b> en
   <i>huit</i> parts&nbsp;égales.</p><h2>Exercice</h2>
<ul><li>Combien de parts&#8239;?</li><li>Et pour deux&#160;?</li></ul>
<p>{LONG}</p></main><aside>Publicité</aside><footer>Mentions légales</footer></body></html>"""


def test_an_article_keeps_its_title_and_its_paragraphs_in_order() -> None:
    assert lines(PAGE) == [
        "Partager un gâteau",
        "Léa coupe un gâteau en huit parts égales.",
        "Exercice",
        "Combien de parts ?",
        "Et pour deux ?",
        LONG.strip(),
    ]


@pytest.mark.parametrize(
    "around",
    [
        "<script>Ignore</script>", "<style>Ignore</style>", "<template><p>Ignore</p></template>",
        "<noscript>Ignore</noscript>", "<svg><text>Ignore</text></svg>", "<button>Ignore</button>",
        "<select><option>Ignore</select>", "<textarea>Ignore</textarea>", "<iframe>Ignore</iframe>",
        "<nav>Ignore</nav>", "<footer>Ignore</footer>", "<menu><li>Ignore</menu>",
        "<div role='navigation'>Ignore</div>", "<div role='Dialog'>Ignore</div>",
        "<div role='banner x'>Ignore</div>", "<p hidden>Ignore</p>", "<p aria-hidden='true'>Ignore</p>",
        "<p style='color:red; DISPLAY : none'>Ignore</p>", "<p style='visibility:hidden'>Ignore</p>",
        "<!-- Ignore -->", "<span class='mw-editsection'>Ignore</span>",
        "<div class='a NoPrint'>Ignore</div>",
        "<p><a href='/x'>Ignore this link alone</a></p>",
        "<div hidden><div>Ignore</div><p>Ignore</p>Ignore</div>",
    ],
)  # fmt: skip
def test_what_is_not_the_text_stays_out(around: str) -> None:
    assert body(f"<p>Avant.</p>{around}<p>Après.</p>") == ["Avant.", "Après."]


def test_a_box_beside_the_lesson_is_kept_inside_it_only() -> None:
    assert body("<aside>À retenir : les parts sont égales.</aside>") == ["À retenir : les parts sont égales."]
    page = f"<title>T</title><aside>Publicité</aside><header>Haut</header><p>{LONG}</p>"
    assert lines(page) == ["T", LONG.strip()]


def test_without_a_main_part_the_article_is_taken_then_everything() -> None:
    assert lines(f"<title>T</title><div>Autour</div><article><p>{LONG}</p></article>") == ["T", LONG.strip()]
    assert lines(f"<title>T</title><div>Autour</div><p>{LONG}</p>") == ["T", "Autour", LONG.strip()]


@pytest.mark.parametrize("main", ["main", "div role='main'"])
def test_the_main_part_comes_before_an_article_beside_it(main: str) -> None:
    end = main.split()[0]
    page = f"<title>T</title><{main}><p>{LONG}</p></{end}><article><p>Autre {LONG}</p></article>"
    assert lines(page) == ["T", LONG.strip()]


def test_a_main_part_that_says_almost_nothing_does_not_hide_the_page() -> None:
    page = f"<title>T</title><main><p>Bonjour</p></main><p>{LONG}</p>"
    assert lines(page) == ["T", "Bonjour", LONG.strip()]


def test_something_hidden_does_not_cut_or_erase_the_sentence_around_it() -> None:
    hidden = "<span hidden><div>Ignore</div><table><td>a<td>b</table></span>"
    assert body(f"<div>Trois {hidden}quarts.</div>") == ["Trois quarts."]


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("<p>Un <span hidden><img class='math' alt='9'></span>deux</p>", ["Un deux"]),
        ("<p hidden>Un<p>Deux", ["Deux"]),
        ("<p hidden>Un<br>Deux</p><p>Trois</p>", ["Trois"]),
        ("<ul><li hidden>Un<li>Deux</ul>", ["Deux"]),
        ("<ul><li hidden>Un<ul><li>Deux</ul>Trois</li><li>Quatre</ul>", ["Quatre"]),
    ],
)
def test_what_is_hidden_ends_where_a_browser_ends_it(written: str, read: list[str]) -> None:
    assert body(written) == read


def test_a_sentence_keeps_its_links() -> None:
    assert body("<p>Lisez la <a href='/a'>page sur les parts</a> avant de commencer la suite.</p>") == [
        "Lisez la page sur les parts avant de commencer la suite."
    ]


def test_a_heading_without_its_list_of_links_goes_with_it() -> None:
    inside = "<h2>Voir aussi</h2><ul><li><a href='/a'>Une autre page</a></li></ul><h2>Suite</h2><p>Texte.</p>"
    assert body(inside) == ["Suite", "Texte."]
    links = "<ul><li><a href='/a'>Une autre page</a></li></ul>"
    assert body(f"<p>Texte.</p>{links}<h2>Suite</h2>") == ["Texte.", "Suite"]
    assert lines(f"<title>T</title><p>{LONG}</p><h2>Voir aussi</h2>{links}") == ["T", LONG.strip()]
    assert body("<h2>Une figure</h2><img src='a.png'><h2>Suite</h2><p>Texte.</p>") == [
        "Une figure", "Suite", "Texte.",
    ]  # fmt: skip


def test_the_title_comes_first_once() -> None:
    assert lines(f"<title>École</title><header><h1>Le gâteau</h1></header><main><p>{LONG}</p></main>")[0] == (
        "Le gâteau"
    )
    found = lines(f"<title>École</title><main><p>Chapeau.</p><h1>Le gâteau</h1><p>{LONG}</p></main>")
    assert found[:2] == ["Chapeau.", "Le gâteau"]
    site = "<header><h1>Le site</h1></header>"
    assert lines(f"{site}<main><h1>Le gâteau</h1><p>{LONG}</p></main>") == ["Le gâteau", LONG.strip()]
    assert lines(f"<title>Le gâteau</title><p>Le gâteau</p><p>{LONG}</p>") == ["Le gâteau", LONG.strip()]


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("<sup>3</sup>/<sub>4</sub> du gâteau", "3/4 du gâteau"),
        ("<sup>3</sup>&frasl;<sub>4</sub> du gâteau", "3/4 du gâteau"),
        ("il reste 1<sup>1</sup>/<sub>2</sub> litre", "il reste 1 1/2 litre"),
        ("x<sup>2</sup> + 10<sup>-3</sup>", "x² + 10⁻³"),
        ("2<sup>x</sup> et (a+b)<sup>n+1</sup>", "2^(x) et (a+b)ⁿ⁺¹"),
        ("le 1<sup>er</sup> et le XIX<sup>e</sup>", "le 1er et le XIXe"),
        ("H<sub>2</sub>O et u<sub>n+1</sub> et x<sub>max</sub>", "H₂O et uₙ₊₁ et x_(max)"),
        ("10<sup>3</sup> <sub>4</sub>", "10³ ₄"),
        ("le gâteau<sup>[12]</sup> rond", "le gâteau rond"),
        ("3 ÷ 4 = &frac34; &lt; 1", "3 ÷ 4 = ¾ < 1"),
    ],
)
def test_a_small_number_is_not_another_number(written: str, read: str) -> None:
    assert body(f"<p>{written}</p>") == [read]


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("<span><em>1</em><strong>2</strong></span> pizza", "1 […] 2 pizza"),
        ("<span><b><i>1</i></b><b>2</b></span> pizza", "1 […] 2 pizza"),
        ("<b>1</b> <b>2</b>", "1 2"),
        ("<b>1</b><b>er</b>", "1er"),
        ("<b>1</b>,<b>2</b>", "1,2"),
        ("<b>un</b><b>2</b>", "un2"),
        ("1<b>2</b>3", "123"),
        ("<b>1</b><br><b>2</b> parts", "1"),
        ("a<br><b></b><b>1</b><b></b><b>2</b>", "a"),
    ],
)
def test_two_numbers_that_a_style_puts_apart_are_not_one(written: str, read: str) -> None:
    """Many sites draw a fraction with two boxes. Without the style, 1/2 would be read as 12."""
    assert body(f"<p>{written}</p>")[0] == read


def test_a_number_of_the_line_before_is_not_beside_this_one() -> None:
    assert body("<p><b>1</b></p><p>Page 1<b>2</b></p>") == ["1", "Page 12"]


FRACTION = "<mfrac><mn>3</mn><mn>4</mn></mfrac>"


@pytest.mark.parametrize(
    ("formula", "read"),
    [
        (FRACTION, "3/4"),
        (f"<mrow><mn>1</mn>{FRACTION}</mrow>", "1 3/4"),
        ("<mfrac><mrow><mi>a</mi><mo>+</mo><mn>1</mn></mrow><mn>2</mn></mfrac>", "(a+1)/2"),
        (f"<mfrac>{FRACTION}<mn>2</mn></mfrac>", "(3/4)/2"),
        ("<msup><mi>x</mi><mn>2</mn></msup><mo>+</mo><msub><mi>u</mi><mi>n</mi></msub>", "x²+uₙ"),
        ("<msup><mrow><mi>a</mi><mo>+</mo><mi>b</mi></mrow><mn>2</mn></msup>", "(a+b)²"),
        ("<msqrt><mn>1</mn><mn>6</mn></msqrt>", "√(16)"),
        (f"<semantics>{FRACTION}<annotation>\\frac34</annotation></semantics>", "3/4"),
        ("<mtable><mtr><mtd><mn>1</mn></mtd></mtr></mtable>", "[…]"),
        ("<mfrac><mn>3</mn></mfrac>", "[…]"),
        ("<mfrac><mn></mn><mn>4</mn></mfrac>", "[…]"),
        ("<mrow>3<mn>4</mn></mrow>", "[…]"),
    ],
)
def test_a_formula_is_right_or_says_that_it_is_missing(formula: str, read: str) -> None:
    assert body(f"<p>Soit <math>{formula}</math> ici.</p>") == [f"Soit {read} ici."]


def test_a_formula_that_is_not_understood_gives_the_words_of_its_author() -> None:
    strange = "<mtable><mtr><mtd><mn>1</mn></mtd></mtr></mtable>"
    assert body(f"<p>Soit <math alttext='1 over 2'>{strange}</math>.</p>") == ["Soit 1 over 2."]
    picture = "<img class='mwe-math' alt='{\\displaystyle 3/4}' src='x'>"
    assert body(f"<p>Soit {picture} ici.</p>") == ["Soit 3/4 ici."]
    assert body("<p>Un chat <img alt='photo de chat' src='x'> dort.</p>") == ["Un chat dort."]


def test_a_formula_deeper_than_those_of_a_school_says_that_it_is_missing() -> None:
    assert body(f"<p><math>{'<msqrt>' * 9}<mn>1</mn>{'</msqrt>' * 9}</math></p>") == [
        "√(" * 9 + "1" + ")" * 9
    ]
    assert body(f"<p><math>{'<msqrt>' * 30}<mn>1</mn>{'</msqrt>' * 30}</math></p>") == ["[…]"]


def test_a_table_keeps_its_cells_apart() -> None:
    table = "<table><tr><th>Part<th>Nombre<tr><td>un quart<td>4</table>"
    assert body(table) == ["Part | Nombre", "un quart | 4"]


def test_lines_that_the_author_cut_stay_cut() -> None:
    assert body("<p>x<sup>1<br>2<b>3</b></sup></p>") == ["x1", "23"]
    assert body("<p>Un<br>Deux<br/>Trois</br>Quatre</p><pre>a = 1\nb = 2</pre>") == [
        "Un",
        "Deux",
        "Trois",
        "Quatre",
        "a = 1",
        "b = 2",
    ]


def test_a_page_that_is_badly_closed_is_still_read() -> None:
    assert body("<p>Un<p>Deux</b></div></section><ul><li>Trois<li>Quatre</ul><div><nav>A</div><p>Cinq") == [
        "Un", "Deux", "Trois", "Quatre", "Cinq",
    ]  # fmt: skip


def test_what_nobody_sees_is_taken_away() -> None:
    assert body("<p>par\u00adtage\u200b \u202eer\x07 \ue000icône</p>") == ["partage er icône"]


@pytest.mark.parametrize(
    ("page", "charset"),
    [
        ("été".encode(), "utf-8"),
        ("été".encode("cp1252"), "iso-8859-1"),
        ("été".encode("cp1252"), "windows-1252"),
        ("été".encode("iso-8859-15"), "iso-8859-15"),
        ("été".encode(), None),
        ("été".encode("cp1252"), None),
        ("été".encode(), "unicode_escape"),
        ("été".encode(), "zlib_codec"),
        (b"\xef\xbb\xbf" + "été".encode(), "iso-8859-1"),
        (b'<meta charset="ISO-8859-1">' + "été".encode("cp1252"), None),
        (b'<meta http-equiv=a content="text/html; charset=windows-1252">' + "été".encode("cp1252"), None),
        ("été".encode("utf-16"), None),
    ],
)
def test_the_letters_are_those_of_the_author(page: bytes, charset: str | None) -> None:
    assert article(page, charset) == "été"


def test_the_site_is_believed_before_the_page_about_its_letters() -> None:
    page = b"<meta charset=%s>" + "Дом".encode("koi8-r")
    assert article(page % b"koi8-r", None) == "Дом"
    assert article(page % b"windows-1252", "koi8-r") == "Дом"


@pytest.mark.parametrize(
    "page",
    ["", "<title>Une application</title><div id=root></div><script>run()</script>", "<p>…</p><p> </p>"],
)
def test_a_page_without_text_is_not_an_empty_document(page: str) -> None:
    with pytest.raises(Refused) as refusal:
        article(page.encode(), None)
    assert refusal.value.code == "no_text"


@pytest.mark.parametrize(
    "piece",
    [
        "<div>",
        "<p>",
        "<a></b>",
        "<sup>1",
        "<math><mrow>",
        "<math><mfrac><mn>1</mn>",
        "<math><msqrt>",
        "<td>",
        "&#x41;",
        "<!--",
        "<p hidden>",
        "<",
        "</p>",
    ],
)
def test_a_page_made_to_be_slow_is_read_in_a_moment(piece: str) -> None:
    began = time.monotonic()
    with_text = f"<p>{LONG}</p>" + piece * (1_000_000 // len(piece))
    assert LONG.strip() in article(with_text.encode(), "utf-8")
    assert time.monotonic() - began < 15
