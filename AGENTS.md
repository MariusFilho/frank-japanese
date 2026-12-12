# Frank Japanese

Use a mora-first, ear-first pronunciation style in lessons and vocabulary
popups. Pair spoken kana in square brackets (such as **[ももたろうわ]** for
**桃太郎は**) with an approximate hyphenated mora hint (**mo-mo-ta-roh-wa**)
and in-page Japanese audio. Reflect actual spoken particles (**は → wa**,
**へ → e**, **を → o**), long vowels, and small **っ** pauses on the exact form
the learner clicked. Keep synthesized speech at a calm study pace and leave a
short pause after the last mora.

Treat furigana as an adjustable scaffold rather than a permanent crutch. Render
kanji with `<ruby>` readings and let readers toggle furigana on or off across
the site while preserving full kana readings, kanji radical breakdowns, and
on/kun clues inside every word popup.

Keep English (`en`) and Brazilian Portuguese (`pt-br`) in lockstep: every
lesson, story, UI string, kanji card, and popup usage example must exist in
both languages with matching paths so the header language switcher moves
directly between counterparts.

Open external references inside an in-page iframe dialog. When a publisher
blocks framing, use a clearly credited embeddable companion on the same topic
where available, and keep the original source available in the same tab. Lesson
and story navigation use ordinary links.

Give each popup headword two or three short examples, with meanings in English
and Brazilian Portuguese. Give each lesson or popup example furigana, an
ear-first reading and in-page audio for the full phrase. Prefer common phrases
and check that the examples match the meaning taught in the lesson or story.

Use recall cards for short prompts learners can answer aloud. Put the spoken
Japanese answer first when the card opens, with furigana, an ear-first hint and
in-page audio. Add a short note when it helps explain the answer.

Check every reading against VOICEVOX before publishing (see
`docs/authoring.md`). When VOICEVOX reads a kanji differently from the
furigana, confirm the furigana is right rather than trusting either side.

When editing lessons, stories, or examples, keep the Brazilian Portuguese
version current. Preserve the Japanese text, furigana, dictionary forms and
English gloss keys across both languages so audio and saved words keep working.
