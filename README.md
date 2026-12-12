# Frank Japanese

[Open Frank Japanese](https://japanese.akitaonrails.com/) · [Português (Brasil)](https://japanese.akitaonrails.com/pt-br/)

This is a sister site to [Frank Korean](https://github.com/akitaonrails/frank-korean). It's for the point where you can sound out kana slowly and still need a dictionary for every other word. The aim is to learn enough Japanese to read a short folktale, then come back for another one.

## Where to start

- [Hiragana](https://japanese.akitaonrails.com/lessons/kana/hiragana/) teaches the whole chart row by row. Each letter has audio, and the lesson explains the beat of Japanese: small **っ**, long vowels and **ん**. Katakana, the first kanji, and particles such as **は** (said *wa*) come next.
- [First words](https://japanese.akitaonrails.com/lessons/everyday/first-words/) gives you words you'll meet again in the stories. Tap **桃** to see "peach", the reading **[もも]**, the beat hint **mo-mo**, its kanji card, and short examples with audio.
- [Momotarō, the Peach Boy](https://japanese.akitaonrails.com/stories/momotaro/) is the first of 53 illustrated tales across four reading levels, from first stories to classic short stories by Akutagawa, Miyazawa Kenji and Dazai. Read a passage, play the Japanese at a study pace, and open the English when you get stuck. Press **Pronunciation** beside the audio to show an ear-first hint under every line, such as **mu-ka-shi-mu-ka-shi**. The choice carries over to every story. They run from the easiest, like the mouse's wedding, to longer tales such as Kaguya-hime, Gon-gitsune and Hōichi. Every story ends with a short card on why it is loved, what it teaches, and a few curiosities.

Kanji are shown with furigana. Use the **あ** button at the top to hide them once you're ready, and turn them back on whenever you need to. A word popup always shows the full reading, so you never lose it. The popup also lists each kanji's meaning, radical, parts and on/kun readings.

Save a word from its popup and it's highlighted wherever it comes up again, including forms like **桃が**. [My words](https://japanese.akitaonrails.com/vocabulary/) lets you look a word up, or recall its meaning before revealing it. Each lesson group ends with a practice page of recall cards you answer aloud. English and Brazilian Portuguese share the same word list in this browser, and the **EN / PT** link at the top switches language on any page.

## Run it locally

Install Hugo 0.170.1 and Go 1.24 or newer, then run:

```sh
hugo server
```

Open the URL Hugo prints. The site uses Hextra and deploys to GitHub Pages once the checks pass on `main`. To run the same checks locally you'll also need Node.js 22 or newer and Python 3:

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```

<details>
<summary>Editing lessons, stories, readings and audio</summary>

[docs/authoring.md](docs/authoring.md) is the full guide: the furigana syntax (`桃[もも]`), word tokens, shortcodes, front matter, and the rules for keeping `content/` (English) and `content-pt-br/` (Portuguese) in lockstep.

The readings, beat hints and audio come from [VOICEVOX](https://voicevox.hiroshiba.jp/) with the 冥鳴ひまり voice. Every reading is checked against the furigana. Run the engine in Docker, then:

```sh
docker run --rm -d -p 50021:50021 voicevox/voicevox_engine:cpu-latest
hugo --minify
python3 scripts/build-speech.py --check     # readings only; writes nothing
python3 scripts/build-speech.py             # hints and audio clips
hugo --minify
```

When VOICEVOX reads a kanji differently from the furigana, the audio follows the furigana and the text goes on a list in `.cache/reading-review.txt`. A person should check that list.

Other generated data:

- Popup examples are written in `data/examples/*.json`. `python3 scripts/build-word-examples.py` merges them into `static/word-examples.json` and checks that every headword has two or three.
- Kanji cards: `python3 scripts/build-kanji.py kanjidic2.xml.gz kradfile` builds `static/kanji-data.mjs`. Learner-friendly meanings live in `data/kanji-overrides.json` and Portuguese radical names in `data/radicals-pt.json`.
- Font: `python3 scripts/subset-font.py` subsets Noto Sans JP to the characters on the site. Rerun it after adding new kanji.
- Art: `python3 scripts/generate-art.py` generates the illustrations from the briefs in `data/art.json`. It needs `GEMINI_API_KEY` to be set.

</details>

## Sources and credits

The [research notes](docs/research.md) cover the decisions behind the kana order, the mora-timed hints, furigana as a scaffold, and graded reading.

- **Speech:** VOICEVOX:冥鳴ひまり. The audio is synthesized with the [VOICEVOX engine](https://github.com/VOICEVOX/voicevox_engine) under the [冥鳴ひまり terms of use](https://meimeihimari.wixsite.com/himari/terms-of-use).
- **Kanji data:** kanji meanings, readings and radicals come from [KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project), and kanji parts from [KRADFILE](https://www.edrdg.org/krad/kradinf.html). Both are by the Electronic Dictionary Research and Development Group and are used under [CC BY-SA 4.0](https://www.edrdg.org/edrdg/licence.html). The adapted meanings in `data/kanji-overrides.json` and the generated `static/kanji-data.mjs` are shared under the same license.
- **Illustrations:** generated with Google Gemini 3 Pro Image (Nano Banana Pro) and stored in `static/art`.
- **Fonts:** Noto Sans JP, Figtree and Instrument Serif, under the SIL Open Font License. The licenses are in `static/fonts`.
- **Text:** the lessons, retold folktales and popup examples were written for this site. The original tales are traditional.
