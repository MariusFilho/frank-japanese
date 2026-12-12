"""Merge the popup examples in data/examples/*.json into static/word-examples.json.

Each source file looks like:

    {"words":  {"桃": [["大[おお]きな桃[もも]が流[なが]れてきました。", "A big peach came floating down.",
                        "Um pêssego grande veio boiando.", "桃"], ...]},
     "senses": {"中": [{"match": ["during", "durante"], "examples": [[...], [...]]}]}}

Rows are [Japanese with [readings], English, Brazilian Portuguese, highlighted
text]. `words` gives the default examples for a dictionary form; `senses`
picks other examples when the gloss on the clicked word contains a keyword.
The script checks that every headword on the built site has two or three
examples. Build the site first (hugo --minify).
"""

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
READING = re.compile(r"([々〆ヶ一-鿿㐀-䶿0-9０-９]+)\[([^\]]+)\]")
HAN = re.compile(r"[㐀-䶿一-鿿]")


class Headwords(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and "data-word" in attrs:
            self.words.add(attrs["data-word"])


def problems_in(rows, where):
    problems = []
    if len(rows) not in (2, 3):
        problems.append(f"{where}: needs 2 or 3 examples, has {len(rows)}")
    for row in rows:
        if len(row) != 4 or not all(isinstance(field, str) and field.strip() for field in row):
            problems.append(f"{where}: each row needs Japanese, English, Portuguese and highlight: {row}")
            continue
        japanese, english, portuguese, highlight = row
        plain = READING.sub(r"\1", japanese)
        if HAN.search(READING.sub("", japanese)) or re.search(r"[\[\]]", plain):
            problems.append(f"{where}: give every kanji a [reading]: {japanese}")
        if highlight not in plain:
            problems.append(f"{where}: highlight {highlight!r} is not in {plain!r}")
        if re.search(r"[0-9A-Za-z]", plain):
            problems.append(f"{where}: no digits or Latin letters in Japanese: {plain}")
        if english == portuguese:
            problems.append(f"{where}: English and Portuguese are identical: {english}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "public")
    parser.add_argument("--sources", type=Path, default=ROOT / "data/examples")
    parser.add_argument("--output", type=Path, default=ROOT / "static/word-examples.json")
    parser.add_argument("--partial", action="store_true", help="Do not require every headword (for checking one file).")
    args = parser.parse_args()

    catalog = {"words": {}, "senses": {}}
    problems = []
    sources = [args.sources] if args.sources.is_file() else sorted(args.sources.glob("*.json"))
    for source in sources:
        data = json.loads(source.read_text(encoding="utf-8"))
        for word, rows in data.get("words", {}).items():
            if word in catalog["words"]:
                problems.append(f"{source.name}: {word} is already defined in another file")
            catalog["words"][word] = rows
            problems += problems_in(rows, f"{source.name}: {word}")
        for word, rules in data.get("senses", {}).items():
            catalog["senses"].setdefault(word, []).extend(rules)
            for rule in rules:
                if not rule.get("match"):
                    problems.append(f"{source.name}: {word} sense rule needs match keywords")
                problems += problems_in(rule.get("examples", []), f"{source.name}: {word} ({'/'.join(rule.get('match', []))})")

    page = Headwords()
    for path in args.site.rglob("index.html"):
        page.feed(path.read_text(encoding="utf-8"))
    if not args.partial:
        missing = sorted(page.words - catalog["words"].keys())
        if missing:
            problems.append(f"{len(missing)} headwords have no examples: {' '.join(missing)}")
    unused = sorted(catalog["words"].keys() - page.words)
    if unused:
        problems.append(f"Examples for words not on the site: {' '.join(unused)}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(f"{len(problems)} problems in the popup examples")

    catalog = {key: dict(sorted(value.items())) for key, value in catalog.items()}
    args.output.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote examples for {len(catalog['words'])} headwords to {args.output}")


if __name__ == "__main__":
    main()
