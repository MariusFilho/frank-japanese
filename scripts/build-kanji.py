"""Build the kanji cards shown in word popups (static/kanji-data.mjs).

Usage:
    hugo --minify
    python3 scripts/build-kanji.py /path/to/kanjidic2.xml.gz /path/to/kradfile

KANJIDIC2 (meanings in English and Portuguese, on and kun readings, classical
radical) and KRADFILE (visual parts) come from the Electronic Dictionary
Research and Development Group: https://www.edrdg.org/edrdg/licence.html
(CC BY-SA 4.0). Short meanings and Portuguese fallbacks that read better for
learners live in data/kanji-overrides.json; radical names in Portuguese live in
data/radicals-pt.json.
"""

import argparse
import gzip
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
HAN = re.compile(r"[㐀-䶿一-鿿]")

# KRADFILE writes some parts with a stand-in kanji; show the actual shape.
PART_SHAPES = {
    "化": "亻", "个": "𠆢", "并": "丷", "刈": "刂", "汁": "氵", "犯": "犭", "艾": "艹",
    "邦": "阝", "阡": "阝", "尚": "⺌", "込": "辶", "礼": "礻", "忙": "忄", "扎": "扌",
    "杰": "灬", "疔": "疒", "初": "衤", "買": "罒", "乞": "𠂉", "老": "耂", "滴": "啇",
}


class Words(HTMLParser):
    def __init__(self):
        super().__init__()
        self.kanji = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and "data-word" in attrs:
            self.kanji.update(HAN.findall(attrs["data-word"] + attrs["data-surface"]))


# Show radicals in the shape Japanese learners meet them.
RADICAL_SHAPES = {"戶": "戸", "靑": "青", "黃": "黄", "黑": "黒", "艸": "艹", "辵": "辶", "邑": "阝", "阜": "阝",
                  "麥": "麦", "齊": "斉", "齒": "歯", "龍": "竜", "龜": "亀"}
RADICAL_NAMES = {"人": "person", "田": "rice field", "巾": "cloth", "攴": "strike", "阝": "mound or city (阝)"}


def radical(number):
    char = chr(0x2F00 + number - 1)
    shape = unicodedata.normalize("NFKC", char)
    shape = RADICAL_SHAPES.get(shape, shape)
    name = unicodedata.name(char).removeprefix("KANGXI RADICAL ").lower()
    return shape, RADICAL_NAMES.get(shape, name)


def readings(rmgroup, kind):
    """Readings without KANJIDIC's prefix/suffix marks; okurigana in parentheses: やす(む)."""
    found = []
    for reading in rmgroup.iter("reading"):
        if reading.get("r_type") == kind:
            stem, _, okurigana = reading.text.strip("-").partition(".")
            text = f"{stem}({okurigana})" if okurigana else stem
            if text not in found:
                found.append(text)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kanjidic", type=Path)
    parser.add_argument("kradfile", type=Path)
    parser.add_argument("--site", type=Path, default=ROOT / "public")
    args = parser.parse_args()

    words = Words()
    for page in args.site.rglob("index.html"):
        words.feed(page.read_text(encoding="utf-8"))

    parts = {}
    for line in args.kradfile.read_bytes().decode("euc_jp").splitlines():
        if line.startswith("#") or " : " not in line:
            continue
        char, components = line.split(" : ")
        parts[char] = [PART_SHAPES.get(part, part) for part in components.split()]

    overrides = json.loads((ROOT / "data/kanji-overrides.json").read_text(encoding="utf-8"))
    radicals_pt = json.loads((ROOT / "data/radicals-pt.json").read_text(encoding="utf-8"))

    with gzip.open(args.kanjidic) as source:
        tree = ET.parse(source)
    catalog, missing = {}, []
    for character in tree.getroot().iter("character"):
        char = character.findtext("literal")
        if char not in words.kanji:
            continue
        rmgroup = character.find("reading_meaning/rmgroup")
        meanings = {"en": [], "pt": []}
        on, kun = [], []
        if rmgroup is not None:
            for meaning in rmgroup.iter("meaning"):
                language = meaning.get("m_lang", "en")
                if language in meanings:
                    meanings[language].append(meaning.text)
            on = readings(rmgroup, "ja_on")
            kun = readings(rmgroup, "ja_kun")
        number = int(character.find("radical/rad_value[@rad_type='classical']").text)
        shape, name = radical(number)
        extra = overrides.get(char, {})
        entry = {
            "en": extra.get("en") or ", ".join(meanings["en"][:3]),
            "pt": extra.get("pt") or ", ".join(meanings["pt"][:3]),
            "radical": shape,
            "radical_en": name,
            "radical_pt": radicals_pt.get(shape, ""),
            "parts": [part for part in parts.get(char, []) if part != char],
            "on": "、".join(on[:3]),
            "kun": "、".join(kun[:3]),
        }
        if not entry["en"] or not entry["pt"] or not entry["radical_pt"]:
            missing.append(f"{char}: en={entry['en']!r} pt={entry['pt']!r} radical {shape} ({name}) pt={entry['radical_pt']!r}")
        catalog[char] = entry

    absent = sorted(words.kanji - catalog.keys())
    if absent:
        missing.append("Not in KANJIDIC2: " + " ".join(absent))
    if missing:
        print("\n".join(missing), file=sys.stderr)
        sys.exit(f"{len(missing)} kanji need data in data/kanji-overrides.json or data/radicals-pt.json")

    source = (ROOT / "static/kanji-data.mjs").read_text(encoding="utf-8")
    body = source.partition("export const kanjiCatalog = ")[2].partition(";\n")[2]
    (ROOT / "static/kanji-data.mjs").write_text(
        "// Generated by scripts/build-kanji.py from KANJIDIC2 and KRADFILE (EDRDG, CC BY-SA 4.0).\n"
        "export const kanjiCatalog = " + json.dumps(dict(sorted(catalog.items())), ensure_ascii=False, indent=0) + ";\n"
        + body,
        encoding="utf-8",
    )
    print(f"Wrote {len(catalog)} kanji")


if __name__ == "__main__":
    main()
