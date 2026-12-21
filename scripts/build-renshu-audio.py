#!/usr/bin/env python3
"""Make the Renshū audio with the same VOICEVOX voice and settings as the story scenes.

Run a local VOICEVOX engine (see scripts/build-speech.py), have ffmpeg on PATH, then:

    python scripts/build-renshu.py
    hugo --minify
    python scripts/build-renshu-audio.py

It reads every Renshū passage player in public/renshu, checks each line against its
furigana exactly as build-speech.py does, and writes:

- static/audio/passages/<fingerprint>.mp3 for each passage (existing files are kept)
- the line readings into static/spoken-japanese.mjs, so the Pronunciation toggle works

Only Renshū is touched: story audio and the word and phrase packs stay as they are.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_speech", ROOT / "scripts" / "build-speech.py")
speech = importlib.util.module_from_spec(spec)
spec.loader.exec_module(speech)


# Old katakana spelling (as in 雨ニモマケズ) is spoken in modern kana.
HISTORICAL = [("サウ", "ソウ"), ("ヰ", "イ"), ("イヽ", "イイ"), ("トイヒ", "トイイ"), ("負[お]ヒ", "負[お]イ"), ("負ヒ", "負イ"),
              ("コハガ", "コワガ"), ("クヮ", "カ"), ("シヅカ", "シズカ")]


def modern(text):
    for old, new in HISTORICAL:
        text = text.replace(old, new)
    return text


def read_line(item):
    """Like build-speech's analyze, but a line VOICEVOX cannot match is read from its furigana alone."""
    text, ruby = item
    text, ruby = modern(text), modern(ruby)
    result, error = speech.analyze(text, ruby)
    if result:
        return text, result, None
    if re.search(r"[A-Za-z]", text):
        # Latin letters (Eメール, NHK) have no furigana: keep VOICEVOX's own reading of the line.
        query = speech.audio_query(text)
        kana = "".join(speech.query_units(query))
        return text, {"query": query, "kana": kana, "hint": speech.hint_for(query, text), "fallback": None}, error
    kana = speech.kana_text(ruby)
    query = speech.audio_query(speech.katakana(kana))
    return text, {"query": query, "kana": kana, "hint": speech.hint_for(query, kana), "fallback": None}, error


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "public")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()

    page = speech.Page()
    for path in sorted((args.site / "renshu").rglob("index.html")):
        page.feed(path.read_text(encoding="utf-8"))
    lines = {}
    for passage in page.passages.values():
        lines.update(passage)
    print(f"{len(page.passages)} passages, {len(lines)} lines")

    with ThreadPoolExecutor(args.workers) as pool:
        # Keyed by the line as written on the page, even when it was read in modern kana.
        results = {original: (result, error)
                   for original, (text, result, error) in zip(lines, pool.map(read_line, lines.items()))}
    notes = sorted(error for _, error in results.values() if error)
    review = ROOT / ".cache/renshu-reading-review.txt"
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(f"{len(notes)} lines read from furigana only; review {review.relative_to(ROOT)}")

    spoken_path = ROOT / "static/spoken-japanese.mjs"
    source = spoken_path.read_text(encoding="utf-8")
    head, _, rest = source.partition("export const spokenJapanese = ")
    readings = json.loads(rest.rpartition(";")[0])
    added = 0
    for text, (result, _) in results.items():
        if readings.get(text) != [result["kana"], result["hint"]]:
            readings[text] = [result["kana"], result["hint"]]
            added += 1
    spoken_path.write_text(head + "export const spokenJapanese = "
                           + json.dumps(dict(sorted(readings.items())), ensure_ascii=False, indent=0) + ";\n",
                           encoding="utf-8")
    print(f"Added {added} readings")

    cache = ROOT / ".cache/speech"
    cache.mkdir(parents=True, exist_ok=True)
    directory = ROOT / "static/audio/passages"
    todo = {name: passage for name, passage in page.passages.items() if not (directory / name).exists()}

    def make(item):
        name, passage = item
        chunks = [speech.synthesize(results[text][0]["query"], speech.PASSAGE_SPEED, cache) for text, _ in passage]
        return name, speech.mp3(chunks)

    with ThreadPoolExecutor(args.workers) as pool:
        for name, data in pool.map(make, todo.items()):
            (directory / name).write_bytes(data)
            print("wrote", name, len(data))
    print(f"Wrote {len(todo)} passages ({len(page.passages) - len(todo)} already there)")


if __name__ == "__main__":
    sys.exit(main())
