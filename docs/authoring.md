# Writing lessons and stories

This guide covers the markup used in `content/` (English) and `content-pt-br/`
(Brazilian Portuguese). Read `AGENTS.md` first.

## Two languages in lockstep

Every page exists at the same path in both trees, for example
`content/stories/momotaro.md` and `content-pt-br/stories/momotaro.md`.

- The Japanese is identical in both files: same tokens, same order, same
  readings, same dictionary forms. Only the glosses (the meaning after `~`),
  the prose, the headings, the translations below `---` in scenes, recall
  prompts and notes, and the front matter text change.
- Front matter keys and values that are not prose (`weight`, `sequence`,
  `image`, `age` numbers, `level`) are the same. `level` stays in English in
  both trees (`First stories`, `Growing readers`, `Longer tales`, `Classic short stories`); the
  templates translate it. Translate `age` (`Ages 5–6` → `5 a 6 anos`).
- Write natural Brazilian Portuguese (você, not tu), not a word-for-word copy.

## Furigana markup

Every kanji needs a reading in square brackets right after it. Okurigana stay
outside the brackets:

```
桃[もも]太郎[たろう]は   大[おお]きな   行[い]きました   鬼[おに]ヶ[が]島[しま]
今日[きょう]  (a reading that spans the whole kanji run)
```

- A bracket covers the run of kanji right before it. Split runs when each
  kanji has its own reading (`日本[にほん]` is fine, so is `日[に]本[ほん]`).
- Write the reading that is actually said in context, including rendaku and
  sound changes (`三本[さんぼん]`, `一[いっ]本[ぽん]`).
- Do not use bare digits or Latin letters in Japanese text. Write numbers in
  kanji with a reading (`三[さん]つ`) or in kana.
- Katakana and hiragana need no brackets.

The build fails if a kanji has no reading. The speech check (below) fails if
the reading disagrees with what a Japanese speech engine hears.

## Word tokens

Lesson examples and story lines are lists of tokens separated by `|`:

```
surface~gloss
surface~dictionary form~gloss
```

- A token is a word as a picture book would space it: a noun with its
  particle, a verb with its endings (`おばあさんは`, `川[かわ]へ`,
  `行[い]きました`). Pages show a space between tokens.
- Give the dictionary form (with readings) whenever the surface is not the
  dictionary form: when a particle is attached or a verb/adjective is
  inflected. `行[い]きました~行[い]く~went`, `川[かわ]へ~川[かわ]~to the river`.
  The dictionary form is the key for saved words and popup examples, so use
  the same spelling for the same word everywhere on the site (check what other
  pages already use with `grep -rho 'data-word=[^ ]*' public | sort | uniq -c`).
- Prefer the common written form: kanji for words learners meet in kanji
  (`山`, `川`, `行く`, `食べる`, `大きい`), kana for words usually written in kana
  (`おじいさん`, `おばあさん`, `ある`, `いる`, `する`, `くる`, `とても`, `ここ`).
- A leading `*` marks a word to notice (key vocabulary of the scene).
- Punctuation stays attached to the token (`いました。`, `「桃[もも]だ!」`); the
  template moves it outside the button.
- Glosses are short and contextual: `went`, `to the river`,
  `the old woman (topic)`. Mark particles in parentheses: (topic) for は,
  (subject) for が, (object) for を. In Portuguese: (tópico), (sujeito),
  (objeto).
- は and へ at the end of a multi-character token are read わ and え, and を is
  read お. When a token ends in は or へ that is not a particle, add the spoken
  form in braces at the end of the surface: `いろは{いろは}~…`.

## Shortcodes

| Shortcode | Use |
| --- | --- |
| `{{< w "桃[もも]" "peach" >}}` | One tappable word. Third argument: dictionary form. Add `{kana}` after the word to fix its sound (`は{は}` for the letter, not the particle). |
| `{{< about >}}…{{< /about >}}` | The closing card of every story, after the reference link. Markdown with exactly three `###` sections (EN: *Why it's loved*, *What it teaches*, *Did you know?*; PT: *Por que é tão querida*, *O que ensina*, *Você sabia?*). Write Japanese with readings, as in `桃[もも]`. |
| `{{< ja "桃[もも]太郎[たろう]" >}}` | Japanese with furigana that is not a word button (headings, notes). |
| `{{< example "tokens" "translation" >}}` | One sentence with a translation, phrase hint and audio. |
| `{{< recall "prompt" "答[こた]え" "note" >}}` | A card learners answer aloud. The answer is Japanese with readings; the note is optional. |
| `{{< sound "あ、い、う" "Hear the row" >}}` | A Listen button for a short Japanese string. |
| `{{< kana "あ~a~the vowel a\|い~i~the vowel i" "Row label" >}}` | A kana chart row. Use `-` for an empty cell. |
| `{{< swatch "#C0392B~赤[あか]~red\|…" >}}`, `{{< mix "a\|b\|result" >}}` | Color lessons. |
| `{{< compass >}}` | North, south, east and west. |
| `{{< scene "art/slug-1.webp" "alt text" >}}` | A story spread (see below). |

Shortcode arguments can contain a plain `|` even inside a Markdown table cell; do not escape it.

## Lessons

Front matter:

```yaml
title: "First words"
description: "One sentence."
weight: 1          # order inside the group
sequence: 6        # order across the whole course
image: art/greetings.webp      # optional banner
image_alt: "What the banner shows."
```

Use `##` headings for sections (they build the in-page contents). Keep prose
short and practical. Every lesson has at least three `example`s and two
`recall` cards. Each group ends with a `practice.md` page made of recall cards
(at least eight) with spoken answers.

External links open in a reference dialog. Add every external URL to a YAML
file in `data/refs/` with `title`, `publisher`, `note` and the Portuguese
`title_pt`, `publisher_pt`, `note_pt`. Add `embed` and `embed_publisher` when a
page that allows framing covers the same topic (check that its response has no
`X-Frame-Options` header and no CSP `frame-ancestors`).

## Stories

```yaml
title: "Momotarō, the Peach Boy"
japanese: "桃[もも]太郎[たろう]"
description: "One sentence."
age: "Ages 5–6"
level: "First stories"
weight: 1
image: art/momotaro-1.webp
content_note: "Optional, for frightening tales."
```

Start with **Before you read** and four to six key words as `w` shortcodes.
Then write exactly two scenes, using `art/<slug>-1.webp` and
`art/<slug>-2.webp`, and make the Japanese match what the picture shows:

```
{{< scene "art/momotaro-1.webp" "Alt text describing the picture." >}}
むかしむかし、~long, long ago|ある~a certain|…
*おばあさんは~おばあさん~the old woman (topic)|*川[かわ]へ~川[かわ]~to the river|行[い]きました。~行[い]く~went
---
Long, long ago, …
The old woman went to the river.
{{< /scene >}}
```

One line of tokens is one sentence or short paragraph; the translation below
`---` has one line per Japanese line, in the same order. End the story with a
short line linking to a reference about the tale.

Reading bands: **First stories** use short sentences, mostly hiragana, polite
past (`〜ました`) and repetition. **Growing readers** add more kanji, plain
connective forms (`〜て`), and dialogue. **Longer tales** use longer scenes,
compound kanji, and some plain-form narration.

## Checking your work

```sh
hugo --minify --panicOnWarning --destination /tmp/frank-check
python3 scripts/build-speech.py --site /tmp/frank-check --check
```

The second command needs a VOICEVOX engine on `127.0.0.1:50021`. It lists each
text whose furigana disagrees with what VOICEVOX hears. Fix the reading if it
is wrong. If the furigana is right and VOICEVOX misreads it even from kana,
rephrase or add a `{spoken}` override.
