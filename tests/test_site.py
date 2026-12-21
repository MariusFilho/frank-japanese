from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import tomllib
import unittest

PUBLIC = Path("public")
# The site may live under a sub-path (GitHub Pages project sites), so read it from hugo.toml.
_BASE_URL = urlsplit(tomllib.loads(Path("hugo.toml").read_text(encoding="utf-8"))["baseURL"])
BASE = _BASE_URL.path if _BASE_URL.path.endswith("/") else _BASE_URL.path + "/"
JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿々]")
HAN = re.compile(r"[㐀-䶿一-鿿々]")
READING = re.compile(r"([々〆ヶ一-鿿㐀-䶿0-9０-９]+)\[([^\]]+)\]")
GROUPS = ("kana", "everyday", "places", "travel")


FINGERPRINTED = re.compile(r"\.[0-9a-f]{64}\.\w+$")


def generated(name):
    source = (PUBLIC / name).read_text(encoding="utf-8")
    return json.loads(source.partition(" = ")[2].partition(";\n")[0])


def plain(text):
    return READING.sub(r"\1", text)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.tags = []
        self.words = []
        self.lines = []
        self.full_lines = []
        self.answers = []
        self.bare_kanji = []
        self.word = None
        self.line = None
        self.answer = None
        self.ruby = 0
        self.rt = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        classes = attrs.get("class", "").split()
        if tag == "p" and "japanese-line" in classes:
            self.line = ""
            self.full_line = ""
        if tag == "p" and "recall-answer" in classes:
            self.answer = ""
        if tag == "button" and "data-word" in attrs:
            self.word = attrs
            self.words.append(attrs)
            attrs["text"] = ""
        if tag == "ruby":
            self.ruby += 1
        if tag == "rt":
            self.rt += 1

    def handle_data(self, data):
        if self.rt:
            return
        inside = self.line is not None or self.answer is not None or self.word is not None
        if inside and not self.ruby and HAN.search(data):
            self.bare_kanji.append(data)
        if self.word is not None:
            self.word["text"] += data
        if self.answer is not None:
            self.answer += data
        if self.line is not None:
            self.full_line += data
            if self.word is None:
                self.line += data

    def handle_endtag(self, tag):
        if tag == "p" and self.line is not None:
            self.lines.append(self.line)
            self.full_lines.append(self.full_line.replace(" ", ""))
            self.line = None
        if tag == "p" and self.answer is not None:
            self.answers.append(self.answer)
            self.answer = None
        if tag == "button":
            self.word = None
        if tag == "ruby":
            self.ruby -= 1
        if tag == "rt":
            self.rt -= 1

    def select(self, tag, *, attr=None, value=None):
        return [
            attrs for name, attrs in self.tags
            if tag == name and (attr is None or attrs.get(attr) == value)
        ]


def audited_pages():
    """Pages covered by the word audio and kanji catalogs. The local Renshū study section has none of those."""
    return [p for p in sorted(PUBLIC.rglob("index.html")) if "renshu" not in p.relative_to(PUBLIC).parts]


def reader_pages(language=PUBLIC):
    for directory in ("lessons", "stories"):
        yield from sorted((language / directory).rglob("index.html"))


class PublishedSite(unittest.TestCase):
    def test_reader_assets_use_content_fingerprints_in_both_languages(self):
        for locale in ("", "pt-br"):
            page = Page(PUBLIC / locale / "lessons/everyday/numbers/index.html")
            [vocabulary] = page.select("script", attr="id", value="frank-vocabulary")
            [stylesheet] = [
                link["href"] for link in page.select("link", attr="rel", value="stylesheet")
                if link["href"].startswith(BASE + "site.")
            ]
            assets = {
                "vocabulary.mjs": vocabulary["src"],
                "site.css": stylesheet,
                "audio/index.json": vocabulary["data-audio-index"],
                "audio/examples/index.json": vocabulary["data-phrase-audio-index"],
                "word-examples.json": vocabulary["data-examples"],
            }
            for name, url in assets.items():
                with self.subTest(asset=name, locale=locale):
                    self.assertTrue(url.startswith(BASE))
                    versioned = PUBLIC / url.removeprefix(BASE)
                    content = versioned.read_bytes()
                    source = Path(name)
                    self.assertEqual(versioned.relative_to(PUBLIC), source.with_name(
                        f"{source.stem}.{sha256(content).hexdigest()}{source.suffix}"
                    ))
                    if name == "vocabulary.mjs":
                        self.assertNotIn(b"from \"./", content)
                    elif name == "site.css":
                        fonts = re.findall(rb'url\("([^"]+)"\)', content)
                        self.assertTrue(fonts)
                        self.assertTrue(all(FINGERPRINTED.search(url.decode()) for url in fonts), fonts)
                    else:
                        self.assertEqual(content, (PUBLIC / name).read_bytes())

    def test_art_and_fonts_are_published_only_with_fingerprints(self):
        for folder, suffix in (("art", ".webp"), ("fonts", ".woff2")):
            files = list((PUBLIC / folder).glob("*" + suffix))
            self.assertTrue(files, folder)
            for file in files:
                self.assertRegex(file.name, FINGERPRINTED, file)
        for path in reader_pages():
            for image in Page(path).select("img"):
                self.assertRegex(image["src"], FINGERPRINTED, path)

    def test_pages_carry_the_build_that_version_txt_names(self):
        version = PUBLIC / "version.txt"
        build = version.read_text(encoding="utf-8") if version.exists() else ""
        if not build:
            self.skipTest("Built without HUGO_PARAMS_BUILD, as in local previews.")
        for locale in ("", "pt-br/"):
            [meta] = [m for m in Page(PUBLIC / locale / "index.html").select("meta") if m.get("name") == "frank-build"]
            self.assertEqual(meta["content"], build)
            self.assertEqual(meta["data-version-url"], BASE + "version.txt")

    def test_internal_navigation_and_assets_use_the_project_prefix(self):
        for path in PUBLIC.rglob("index.html"):
            if "/page/" in str(path):
                continue
            for tag, attrs in Page(path).tags:
                if tag not in ("a", "img", "link", "script", "audio"):
                    continue
                url = attrs.get("href") or attrs.get("src") or ""
                link = urlsplit(url)
                if link.scheme or link.netloc or not link.path:
                    continue
                with self.subTest(page=path, link=url):
                    self.assertTrue(link.path.startswith(BASE))
                    target = PUBLIC / unquote(link.path[len(BASE):])
                    self.assertTrue(target.is_file() or (target / "index.html").is_file())

    def test_all_external_references_preview_in_the_same_page(self):
        site_host = _BASE_URL.netloc
        reference_count = 0
        for path in reader_pages():
            page = Page(path)
            for link in page.select("a"):
                self.assertNotEqual(link.get("target"), "_blank", f"New-window link in {path}")
                target = urlsplit(link.get("href", ""))
                if target.scheme not in {"http", "https"} or target.netloc == site_host or link.get("rel") == "license":
                    continue
                self.assertEqual(link.get("aria-haspopup"), "dialog", f"External link in {path}")
                for field in ("data-reference", "data-publisher", "data-reference-note"):
                    self.assertTrue(link.get(field), f"Missing {field} for {target.geturl()} in {path}")
                self.assertEqual(len(page.select("dialog", attr="id", value="reference-dialog")), 1)
                reference_count += 1
        self.assertGreaterEqual(reference_count, 14)

    def test_portuguese_references_are_translated(self):
        for path in reader_pages(PUBLIC / "pt-br"):
            english = Page(PUBLIC / path.relative_to(PUBLIC / "pt-br"))
            ours = [link for link in Page(path).select("a") if "data-reference" in link]
            theirs = [link for link in english.select("a") if "data-reference" in link]
            # A Portuguese page may link the Portuguese edition of the same source.
            self.assertEqual(len(ours), len(theirs), path)
            for mine, other in zip(ours, theirs):
                self.assertNotEqual(mine["data-reference-note"], other["data-reference-note"], path)

    def test_home_links_to_first_words_kana_and_stories(self):
        for locale in ("", "pt-br/"):
            home = Page(PUBLIC / locale / "index.html")
            links = {a["href"] for a in home.select("a") if "href" in a}
            self.assertTrue({
                BASE + locale + "lessons/everyday/first-words/",
                BASE + locale + "lessons/kana/",
                BASE + locale + "stories/",
                BASE + locale + "vocabulary/",
            }.issubset(links))

    def test_browse_lists_every_reader_page_and_story_group(self):
        expected = {BASE, BASE + "vocabulary/"}
        for directory in ("lessons", "stories"):
            expected.update(BASE + path.parent.relative_to(PUBLIC).as_posix() + "/"
                            for path in (PUBLIC / directory).rglob("index.html"))
        for page_path in ["index.html", "lessons/kana/hiragana/index.html", "stories/momotaro/index.html"]:
            with self.subTest(page=page_path):
                page = Page(PUBLIC / page_path)
                [menu] = page.select("details", attr="class", value="browse-menu")
                self.assertNotIn("open", menu)
                links = [link for link in page.select("a") if "data-browse-page" in link]
                self.assertEqual({urlsplit(link["href"]).path for link in links}, expected)
                self.assertEqual(len([link for link in links if link.get("aria-current") == "page"]), 1)
                story_groups = {link["href"].split("#", 1)[1] for link in links if "#" in link["href"]}
                story_index = Page(PUBLIC / "stories/index.html")
                self.assertEqual(story_groups, {group["id"] for group in story_index.select(
                    "section", attr="class", value="story-group")})

    def test_language_switch_links_counterparts_and_furigana_toggle_is_present(self):
        for path in reader_pages():
            portuguese = PUBLIC / "pt-br" / path.relative_to(PUBLIC)
            with self.subTest(page=path):
                self.assertTrue(portuguese.is_file())
                for page, current in ((Page(path), "en"), (Page(portuguese), "pt-BR")):
                    switch = [a for a in page.select("a") if a.get("hreflang") in ("en", "pt-BR")]
                    hrefs = {a["hreflang"]: a["href"] for a in switch}
                    self.assertEqual(hrefs["en"], BASE + path.parent.relative_to(PUBLIC).as_posix() + "/")
                    self.assertEqual(hrefs["pt-BR"], BASE + "pt-br/" + path.parent.relative_to(PUBLIC).as_posix() + "/")
                    self.assertEqual([a["hreflang"] for a in switch if a.get("aria-current") == "true"], [current])
                    toggles = [b for b in page.select("button") if "data-furigana-toggle" in b]
                    # One in the header, plus a switch before the text of the page (and of each story card).
                    self.assertEqual(len([b for b in toggles if "furigana-switch" not in b.get("class", "")]), 1)
                    self.assertGreaterEqual(len([b for b in toggles if "furigana-switch" in b.get("class", "")]), 1)

    def test_story_reference_dialogs_offer_real_embeds(self):
        for path in (PUBLIC / "stories").glob("*/index.html"):
            page = Page(path)
            links = [attrs for attrs in page.select("a") if attrs.get("data-reference")]
            self.assertGreaterEqual(len(links), 1, path)
            embeds = [link for link in links if link.get("data-reference-embed")]
            self.assertTrue(embeds or all(link["href"].startswith("https://") for link in links), path)
            for link in embeds:
                self.assertEqual(urlsplit(link["data-reference-embed"]).scheme, "https")
                self.assertTrue(link["data-embed-publisher"])
            [frame] = page.select("iframe", attr="id", value="reference-frame")
            self.assertNotIn("src", frame)
            self.assertIn("sandbox", frame)

    def test_each_story_audio_player_covers_the_complete_passage(self):
        for path in (PUBLIC / "stories").glob("*/index.html"):
            page = Page(path)
            players = page.select("audio")
            self.assertEqual(len(players), 2)
            spoken = []
            for player in players:
                script = player["data-passage"]
                spoken.extend(script.splitlines())
                self.assertEqual(plain(player["data-passage-ruby"]).splitlines(), script.splitlines())
                self.assertIn("controls", player)
                self.assertEqual(player["preload"], "none")
                name = sha256(script.encode()).hexdigest()[:20] + ".mp3"
                self.assertEqual(player["src"], BASE + "audio/passages/" + name)
                clip = (PUBLIC / "audio" / "passages" / name).read_bytes()
                self.assertGreater(len(clip), 15_000)
                self.assertEqual(clip[0], 0xFF)
                self.assertEqual(clip[1] & 0xE0, 0xE0)
            self.assertEqual(spoken, page.full_lines)

    def test_each_renshu_audio_player_has_its_recording(self):
        players = [p for path in (PUBLIC / "renshu").rglob("index.html") for p in Page(path).select("audio")]
        self.assertTrue(players)
        for player in players:
            script = player["data-passage"]
            name = sha256(script.encode()).hexdigest()[:20] + ".mp3"
            with self.subTest(passage=name):
                self.assertEqual(player["src"], BASE + "audio/passages/" + name)
                clip = (PUBLIC / "audio" / "passages" / name).read_bytes()
                self.assertGreater(len(clip), 15_000)
                self.assertEqual(clip[0], 0xFF)

    def test_every_story_line_has_a_pronunciation_hint_behind_a_toggle(self):
        readings = generated("spoken-japanese.mjs")
        for language in (PUBLIC, PUBLIC / "pt-br"):
            for path in (language / "stories").glob("*/index.html"):
                page = Page(path)
                hints = [p["data-line-pronunciation"] for p in page.select("p") if "data-line-pronunciation" in p]
                with self.subTest(page=path):
                    self.assertEqual(hints, page.full_lines)
                    for line in hints:
                        self.assertTrue(readings[line][1], line)
                    toggles = [b for b in page.select("button") if "data-line-hint-toggle" in b]
                    self.assertEqual(len(toggles), len(page.select("audio")))
                    self.assertTrue(all(b["aria-pressed"] == "false" for b in toggles))

    def test_story_spreads_and_word_glosses(self):
        stories = sorted((PUBLIC / "stories").glob("*/index.html"))
        self.assertEqual(len(stories), 53)
        for path in stories:
            with self.subTest(story=path.parent.name):
                story = Page(path)
                self.assertEqual(len(story.select("section", attr="class", value="spread")), 2)
                self.assertGreaterEqual(len(story.select("details")), 2)
                self.assertGreater(len(story.words), 20)
                self.assertFalse(any(JAPANESE.search(line) or "*" in line for line in story.lines))
                for image in story.select("img"):
                    self.assertTrue(image["alt"])

    def test_every_kanji_has_furigana_and_every_word_is_complete(self):
        for language in (PUBLIC, PUBLIC / "pt-br"):
            for path in reader_pages(language):
                page = Page(path)
                with self.subTest(page=path):
                    self.assertEqual(page.bare_kanji, [])
                    for word in page.words:
                        self.assertTrue(word["data-word"])
                        self.assertTrue(word["data-gloss"])
                        self.assertNotIn("*", word["data-word"])
                        self.assertNotIn("[", word["data-word"] + word["data-surface"])
                        self.assertEqual(word["lang"], "ja")
                        self.assertEqual(word["text"].replace(" ", ""), word["data-surface"])
                        self.assertFalse(HAN.search(word["data-reading"] + word["data-lemma-reading"]))

    def test_each_published_word_and_headword_has_a_reading_and_audio(self):
        readings = generated("spoken-japanese.mjs")
        audio = PUBLIC / "audio"
        index = json.loads((audio / "index.json").read_text(encoding="utf-8"))
        packs = [(audio / name).read_bytes() for name in index["packs"]]
        for path in audited_pages():
            page = Page(path)
            terms = {word[field] for word in page.words for field in ("data-word", "data-surface")}
            terms.update(
                attrs["data-say"] for tag, attrs in page.tags
                if tag == "button" and "data-say" in attrs and "data-audio-library" not in attrs
            )
            for term in terms:
                with self.subTest(term=term, page=path):
                    self.assertTrue(readings.get(term), f"Missing reading for {term!r}")
                    kana, hint = readings[term]
                    self.assertFalse(HAN.search(kana))
                    self.assertRegex(hint, r"^[a-z' ,.?!-]+$")
                    self.assertIn(term, index["clips"])
                    bucket, start, length = index["clips"][term]
                    clip = packs[bucket][start : start + length]
                    self.assertEqual(len(clip), length)
                    self.assertGreater(length, 100)
                    self.assertEqual(clip[0], 0xFF)
                    self.assertEqual(clip[1] & 0xE0, 0xE0)

    def test_particles_are_spoken_as_wa_e_and_o(self):
        readings = generated("spoken-japanese.mjs")
        self.assertEqual(readings["おばあさんは"][0], "おばあさんわ")
        self.assertEqual(readings["川へ"], ["かわえ", "ka-wa-e"])
        self.assertTrue(readings["桃"][1] == "mo-mo")

    def test_lesson_examples_answers_and_popup_examples_have_full_phrase_audio(self):
        catalog = json.loads((PUBLIC / "word-examples.json").read_text(encoding="utf-8"))
        audio = PUBLIC / "audio" / "examples"
        index = json.loads((audio / "index.json").read_text(encoding="utf-8"))
        packs = [(audio / name).read_bytes() for name in index["packs"]]
        readings = generated("spoken-japanese.mjs")
        headwords = {word["data-word"] for path in audited_pages() for word in Page(path).words}
        self.assertEqual(set(catalog["words"]), headwords)
        phrases = set()
        for language in (PUBLIC, PUBLIC / "pt-br"):
            for path in (language / "lessons").rglob("index.html"):
                page = Page(path)
                spoken = [attrs["data-say"] for attrs in page.select("button", attr="data-audio-library", value="examples")]
                hints = [attrs["data-phrase-pronunciation"] for attrs in page.select("p") if "data-phrase-pronunciation" in attrs]
                example_lines = [line for line, attrs in zip(page.full_lines, page.select("p", attr="class", value="japanese-line"))]
                compact = lambda texts: [text.replace(" ", "") for text in texts]
                self.assertCountEqual(compact(spoken), compact(example_lines + page.answers), path)
                self.assertEqual(hints, spoken, path)
                cards = page.select("details", attr="class", value="recall")
                self.assertEqual(len(cards), len(page.answers), path)
                self.assertTrue(all("open" not in card for card in cards), path)
                phrases.update(spoken)
        groups = list(catalog["words"].values())
        groups.extend(rule["examples"] for rules in catalog["senses"].values() for rule in rules)
        for rows in groups:
            self.assertIn(len(rows), (2, 3))
            for japanese, english, portuguese, highlight in rows:
                self.assertTrue(JAPANESE.search(japanese))
                self.assertFalse(HAN.search(READING.sub("", japanese)), japanese)
                self.assertRegex(english, r"[A-Za-z]")
                self.assertRegex(portuguese, r"[A-Za-z]")
                self.assertNotEqual(english, portuguese)
                self.assertIn(highlight, plain(japanese))
                phrases.add(plain(japanese))
        self.assertTrue(phrases <= readings.keys())
        self.assertEqual(phrases, index["clips"].keys())
        for phrase in phrases:
            bucket, start, length = index["clips"][phrase]
            clip = packs[bucket][start : start + length]
            self.assertEqual(len(clip), length)
            self.assertGreater(length, 100)
            self.assertEqual(clip[0], 0xFF)

    def test_kanji_cards_cover_every_kanji_on_the_site(self):
        catalog = generated("kanji-data.mjs")
        used = set()
        for path in audited_pages():
            for word in Page(path).words:
                used.update(HAN.findall(word["data-word"] + word["data-surface"]))
        used.discard("々")  # The repetition mark in 次々 repeats the kanji before it; it has no card of its own.
        self.assertTrue(used)
        for char in used:
            with self.subTest(kanji=char):
                entry = catalog[char]
                self.assertTrue(entry["en"])
                self.assertTrue(entry["pt"])
                self.assertTrue(entry["radical"])
                self.assertTrue(entry["on"] or entry["kun"])

    def test_starter_vocabulary_and_story_share_the_same_headword(self):
        lesson = Page(PUBLIC / "lessons/everyday/first-words/index.html")
        story = Page(PUBLIC / "stories/momotaro/index.html")
        for key in ("桃", "おばあさん", "川"):
            with self.subTest(word=key):
                self.assertGreaterEqual(len([w for w in lesson.words if w["data-word"] == key]), 2)
                self.assertGreaterEqual(len([w for w in story.words if w["data-word"] == key]), 2)

    def test_each_lesson_group_has_practice_and_links_to_the_next_group(self):
        following = ("everyday/first-words", "places/home", "travel/airport", None)
        for section, after in zip(GROUPS, following):
            for locale in ("", "pt-br"):
                prefix = BASE + (locale + "/" if locale else "") + "lessons/"
                page = Page(PUBLIC / locale / "lessons" / section / "practice/index.html")
                self.assertGreaterEqual(len(page.answers), 8)
                links = page.select("a", attr="class", value="next-page")
                self.assertEqual([link["href"] for link in links], [prefix + after + "/"] if after else [])

    def test_color_swatches_retain_their_background_and_gloss(self):
        page = Page(PUBLIC / "lessons/everyday/colors/index.html")
        swatches = page.select("span", attr="class", value="swatch-color")
        self.assertGreaterEqual(len(swatches), 6)
        self.assertTrue(all(re.search(r"background:#[0-9A-Fa-f]{6}", s["style"]) for s in swatches))

    def test_brazilian_portuguese_mirrors_the_japanese_of_every_page(self):
        english_pages = {path.relative_to(PUBLIC) for path in reader_pages()}
        portuguese_pages = {path.relative_to(PUBLIC / "pt-br") for path in reader_pages(PUBLIC / "pt-br")}
        self.assertEqual(english_pages, portuguese_pages)
        for relative in sorted(english_pages):
            english = Page(PUBLIC / relative)
            portuguese = Page(PUBLIC / "pt-br" / relative)
            with self.subTest(page=str(relative)):
                key = lambda page: [(w["data-word"], w["data-surface"], w["data-reading"]) for w in page.words]
                self.assertEqual(key(portuguese), key(english))
                self.assertEqual(portuguese.full_lines, english.full_lines)
                self.assertEqual(portuguese.answers, english.answers)
                if english.words:
                    glosses = [w["data-gloss"] for w in portuguese.words]
                    self.assertNotEqual(glosses, [w["data-gloss"] for w in english.words])

    def test_every_story_ends_with_an_about_card_with_readings(self):
        for language in (PUBLIC, PUBLIC / "pt-br"):
            for path in sorted((language / "stories").glob("*/index.html")):
                html = path.read_text(encoding="utf-8")
                cards = re.findall(r"<aside class=\"?story-about.*?</aside>", html, re.S)
                with self.subTest(page=path):
                    self.assertEqual(len(cards), 1)
                    self.assertEqual(len(re.findall(r"<h3", cards[0])), 3)
                    bare = re.sub(r"<[^>]*>", "", re.sub(r"<ruby>.*?</ruby>", "", cards[0], flags=re.S))
                    self.assertGreater(len(bare), 600)
                    self.assertIsNone(re.search(r"[\u3400-\u9fff]", bare), "Every kanji in the card needs a [reading]")

    def test_home_page_has_a_story_card_for_every_story_with_one_shown(self):
        for locale in ("", "pt-br/"):
            cards = [s for s in Page(PUBLIC / locale / "index.html").select("section") if "data-home-story" in s]
            stories = sorted(p.parent.name for p in (PUBLIC / locale / "stories").glob("*/index.html"))
            self.assertEqual(sorted(c["data-home-story"] for c in cards), stories)
            self.assertEqual([c["data-home-story"] for c in cards if "hidden" not in c], ["momotaro"])

    def test_no_page_shows_raw_furigana_markup(self):
        raw = re.compile(r"[\u3400-\u9fff々]\[[\u3040-\u30ff]+\]")
        for path in PUBLIC.rglob("*.html"):
            text = re.sub(r"<[^>]*>", "", path.read_text(encoding="utf-8"))
            with self.subTest(page=path):
                self.assertIsNone(raw.search(text))

    def test_interface_strings_exist_in_both_languages(self):
        english = tomllib.loads(Path("i18n/en.toml").read_text(encoding="utf-8"))
        portuguese = tomllib.loads(Path("i18n/pt-br.toml").read_text(encoding="utf-8"))
        self.assertLessEqual(english.keys(), portuguese.keys())


if __name__ == "__main__":
    unittest.main()
