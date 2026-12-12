"""Build ear-first readings and Japanese audio for the site with VOICEVOX.

Run a local VOICEVOX engine first, for example:

    docker run --rm -p 50021:50021 voicevox/voicevox_engine:cpu-latest

Then build the site and run this script:

    hugo --minify
    python3 scripts/build-speech.py
    hugo --minify --cleanDestinationDir

VOICEVOX analyzes each word, phrase and story line. Its kana is checked mora by
mora against the furigana written in the content, so a misread kanji fails the
build instead of reaching a learner. The script writes:

- static/spoken-japanese.mjs: spoken kana and the ear-first hint for each text
- static/audio/: word clips packed into .bin files with an index
- static/audio/examples/: phrase clips for lesson examples, recall answers and popups
- static/audio/passages/: one MP3 per story scene

Clips are cached in .cache/speech, so later runs only synthesize what changed.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import wave

ROOT = Path(__file__).resolve().parent.parent
ENGINE = "http://127.0.0.1:50021"
SPEAKER = 14  # 冥鳴ひまり (Meimei Himari), normal style
WORD_SPEED = 0.8
PHRASE_SPEED = 0.85
PASSAGE_SPEED = 0.9
READING = re.compile(r"([々〆ヶ一-鿿㐀-䶿0-9０-９]+)\[([^\]]+)\]")
OVERRIDE = re.compile(r"(.+)\{([^}]+)\}")
SMALL = set("ゃゅょぁぃぅぇぉゎ")
VOWELS = set("あいうえお")
PARTICLES = {"は": "わ", "へ": "え", "を": "お"}
SAME = {("ぢ", "じ"), ("づ", "ず")}
STRETCH = {"a": "ah", "i": "ii", "u": "uu", "e": "eh", "o": "oh"}


def plain_text(text):
    return READING.sub(r"\1", text)


def kana_text(text):
    return READING.sub(r"\2", text)


def hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def mora_units(kana):
    units = []
    for char in kana:
        if hiragana(char) in SMALL and units:
            units[-1] += char
        elif "ぁ" <= hiragana(char) <= "ゖ" or char == "ー":
            units.append(char)
    return units


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = {}
        self.phrases = {}
        self.word_says = {}
        self.passages = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and "data-word" in attrs:
            if "data-key" in attrs:
                self.words[attrs["data-key"]] = attrs["data-key"]
            else:
                self.words[attrs["data-surface"]] = attrs.get("data-ruby") or attrs["data-surface"]
            self.words[attrs["data-word"]] = attrs.get("data-lemma-ruby") or attrs["data-word"]
        if tag == "button" and "data-say" in attrs:
            ruby = attrs.get("data-ruby") or attrs["data-say"]
            target = self.phrases if attrs.get("data-audio-library") == "examples" else self.word_says
            target[attrs["data-say"]] = ruby
        if tag == "audio" and "data-passage" in attrs:
            name = Path(attrs["src"]).name
            script = attrs["data-passage"]
            if name != f"{sha256(script.encode()).hexdigest()[:20]}.mp3":
                raise ValueError(f"Invalid passage fingerprint for {name}")
            rubies = attrs["data-passage-ruby"].split("\n")
            self.passages[name] = list(zip(script.split("\n"), rubies))


def post(path, body=None, **params):
    url = f"{ENGINE}{path}?{urllib.parse.urlencode(params)}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def audio_query(text):
    return json.loads(post("/audio_query", text=text, speaker=SPEAKER))


def query_units(query):
    units = []
    for phrase in query["accent_phrases"]:
        units.extend(hiragana(mora["text"]) for mora in phrase["moras"])
    return units


def align(written, query):
    """Return display units for the written kana, or None if VOICEVOX read something else."""
    heard = query_units(query)
    if len(written) != len(heard):
        return None
    display = []
    for unit, sound in zip(written, heard):
        plain = hiragana(unit)
        if plain == sound or (plain, sound) in SAME:
            display.append(unit)
        elif plain in PARTICLES and PARTICLES[plain] == sound:
            display.append(sound)
        elif plain in ("う", "い", "ー") and sound in VOWELS | {"ー"}:
            display.append(unit)
        elif plain in VOWELS and sound == "ー":
            display.append(unit)
        else:
            return None
    return display


def beat(mora, following):
    consonant = mora.get("consonant") or ""
    vowel = mora["vowel"]
    if vowel == "N":
        return "m" if (following or "").startswith(("b", "m", "p")) else "n"
    if vowel == "cl":
        if not following or following.startswith(("ch", "ts")):
            return "t"
        return "s" if following.startswith("sh") else following[0]
    if vowel in "AIUEO":
        return consonant or vowel.lower()
    return consonant + vowel


def hint_for(query, text):
    phrases = []
    for phrase in query["accent_phrases"]:
        moras = phrase["moras"]
        beats = []
        for index, mora in enumerate(moras):
            following = moras[index + 1].get("consonant") if index + 1 < len(moras) else None
            if following is None and index + 1 < len(moras):
                following = moras[index + 1]["vowel"].lower()
            sound = beat(mora, following)
            previous = beats[-1] if beats else ""
            long = (not mora.get("consonant") and mora["vowel"] in "aiueo" and previous
                    and previous[-1] == mora["vowel"] and not previous.endswith(("h", "ii", "uu")))
            if long:
                beats[-1] = previous[:-1] + STRETCH[mora["vowel"]]
            else:
                beats.append(sound)
        words = "-".join(beats)
        if phrase.get("pause_mora"):
            words += ","
        phrases.append(words)
    hint = " ".join(phrases).rstrip(",")
    ending = text.rstrip()[-1:] if text.strip() else ""
    return hint + {"。": ".", "？": "?", "?": "?", "！": "!", "!": "!", ".": "."}.get(ending, "")


def spoken_display(display_units, query):
    parts, start = [], 0
    for phrase in query["accent_phrases"]:
        end = start + len(phrase["moras"])
        parts.append("".join(display_units[start:end]) + ("、" if phrase.get("pause_mora") else ""))
        start = end
    return " ".join(parts).replace("、 ", "、").rstrip("、")


def katakana(text):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


def analyze(text, ruby):
    """Read text with VOICEVOX and check it against the furigana in `ruby`."""
    if spoken := OVERRIDE.fullmatch(text):
        # The content gives the exact sound, as for the letter は in a kana chart.
        kana = spoken.group(2)
        query = audio_query(katakana(kana))
        heard = "".join(query_units(query))
        if heard != hiragana(kana):
            return None, f"{text!r}: content says {kana!r}, VOICEVOX hears {heard!r}"
        return {"query": query, "kana": kana, "hint": hint_for(query, kana), "fallback": None}, None
    written = mora_units(kana_text(ruby))
    query = audio_query(text)
    display = align(written, query)
    fallback = None
    if display is None:
        # VOICEVOX disagrees with the furigana. Read each kanji word from its
        # furigana in katakana, so hiragana particles stay recognizable, and
        # report it so a person can confirm the furigana is right.
        fallback = "".join(query_units(query))
        query = audio_query(READING.sub(lambda match: katakana(match.group(2)), ruby))
        display = align(written, query)
    if display is None:
        heard = "".join(query_units(query))
        return None, f"{text!r}: content says {''.join(written)!r}, VOICEVOX hears {heard!r}"
    return {"query": query, "kana": spoken_display(display, query), "hint": hint_for(query, text),
            "fallback": fallback and f"{text}: furigana {''.join(written)} / VOICEVOX {fallback}"}, None


def synthesize(query, speed, cache):
    query = dict(query, speedScale=speed, prePhonemeLength=0.1, postPhonemeLength=0.35)
    key = sha256(json.dumps([SPEAKER, query], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    path = cache / f"{key}.wav"
    if not path.exists():
        path.write_bytes(post("/synthesis", query, speaker=SPEAKER))
    return path.read_bytes()


def pcm(wav_bytes):
    with wave.open(io.BytesIO(wav_bytes)) as reader:
        return reader.getframerate(), reader.readframes(reader.getnframes())


def mp3(wav_chunks, pause=0.45):
    rate, frames = None, bytearray()
    for index, chunk in enumerate(wav_chunks):
        rate, data = pcm(chunk)
        if index:
            frames.extend(b"\0\0" * round(rate * pause))
        frames.extend(data)
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "pipe:0",
         "-af", "loudnorm=I=-18:TP=-2", "-ar", "24000", "-acodec", "libmp3lame", "-b:a", "48k",
         "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"],
        input=bytes(frames), capture_output=True, check=True,
    ).stdout


def write_packs(clips, output):
    packs = [bytearray() for _ in range(32)]
    index = {}
    for text, data in sorted(clips.items()):
        bucket = sha256(text.encode()).digest()[0] % len(packs)
        index[text] = [bucket, len(packs[bucket]), len(data)]
        packs[bucket].extend(data)
    output.mkdir(parents=True, exist_ok=True)
    names = []
    for number, pack in enumerate(packs):
        name = f"{number:02x}-{sha256(pack).hexdigest()[:12]}.bin"
        (output / name).write_bytes(pack)
        names.append(name)
    for old in output.glob("[0-9a-f][0-9a-f]-*.bin"):
        if old.name not in names:
            old.unlink()
    (output / "index.json").write_text(
        json.dumps({"packs": names, "clips": index}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(index)} clips to {output.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "public")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--readings-only", action="store_true", help="Write readings without writing audio.")
    parser.add_argument("--check", action="store_true", help="Only check readings against the furigana; write nothing.")
    parser.add_argument("--examples", type=Path, default=ROOT / "static/word-examples.json")
    parser.add_argument("--only-examples", action="store_true", help="With --check: only check the popup examples.")
    args = parser.parse_args()

    page = Page()
    for path in args.site.rglob("index.html"):
        page.feed(path.read_text(encoding="utf-8"))
    catalog = json.loads(args.examples.read_text(encoding="utf-8"))
    rows = [row for rows in catalog["words"].values() for row in rows]
    rows += [row for rules in catalog["senses"].values() for rule in rules for row in rule["examples"]]
    for row in rows:
        page.phrases[plain_text(row[0])] = row[0]

    if args.only_examples:
        page.words, page.word_says, page.passages = {}, {}, {}
        page.phrases = {plain_text(row[0]): row[0] for row in rows}
    words = {**page.words, **page.word_says}
    texts = {**words, **page.phrases}
    for lines in page.passages.values():
        texts.update(lines)

    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(zip(texts, pool.map(lambda item: analyze(*item), texts.items())))
    errors = [error for _, error in results.values() if error]
    if errors:
        print("\n".join(sorted(errors)), file=sys.stderr)
        sys.exit(f"{len(errors)} readings disagree with the furigana. Fix the content or add a {{spoken}} override.")

    fallbacks = sorted(result["fallback"] for result, _ in results.values() if result["fallback"])
    review = ROOT / ".cache/reading-review.txt"
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text("\n".join(fallbacks) + "\n", encoding="utf-8")
    print(f"{len(fallbacks)} texts read from furigana because VOICEVOX read the kanji differently; review {review.relative_to(ROOT)}")
    if args.check:
        print(f"All {len(results)} readings match the furigana")
        return
    readings = {text: [result["kana"], result["hint"]] for text, (result, _) in sorted(results.items())}
    (ROOT / "static/spoken-japanese.mjs").write_text(
        "// Generated by scripts/build-speech.py from VOICEVOX readings checked against the site's furigana.\n"
        "export const spokenJapanese = " + json.dumps(readings, ensure_ascii=False, indent=0) + ";\n",
        encoding="utf-8",
    )
    print(f"Checked {len(readings)} readings")
    if args.readings_only:
        return

    cache = ROOT / ".cache/speech"
    cache.mkdir(parents=True, exist_ok=True)

    def clip(item):
        text, speed = item
        return text, mp3([synthesize(results[text][0]["query"], speed, cache)])

    with ThreadPoolExecutor(args.workers) as pool:
        write_packs(dict(pool.map(clip, [(t, WORD_SPEED) for t in words])), ROOT / "static/audio")
        write_packs(dict(pool.map(clip, [(t, PHRASE_SPEED) for t in page.phrases])), ROOT / "static/audio/examples")

        def passage(item):
            name, lines = item
            return name, mp3([synthesize(results[text][0]["query"], PASSAGE_SPEED, cache) for text, _ in lines])

        directory = ROOT / "static/audio/passages"
        directory.mkdir(parents=True, exist_ok=True)
        written = dict(pool.map(passage, page.passages.items()))
    for name, data in written.items():
        (directory / name).write_bytes(data)
    for old in directory.glob("*.mp3"):
        if old.name not in written:
            old.unlink()
    print(f"Wrote {len(written)} story passages")


if __name__ == "__main__":
    main()
