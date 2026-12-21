#!/usr/bin/env python3
"""Build the local Renshū study pages from one transcription per block of sheets.

Source: renshu-src/<level>/<level><start>.txt (one file per ten sheets, e.g. h/h101.txt = H 101-110).
Output: content/renshu/... (English) and content-pt-br/renshu/... (Portuguese), same paths, same Japanese.

Line format of a source file (blank lines and lines starting with ';' are ignored):

  # H 103b                         sheet heading (the code printed on the sheet)
  @ 行動[こうどう]と状況[じょうきょう] | Action and situation | Ação e situação      sheet topic: ja | en | pt
  ! 例[れい]にならって… | Rewrite… | Reescreva…      instruction: ja | en | pt
  > tok|tok|tok                    one sentence as word tokens (example shortcode)
  = English line | Linha em português              translation of the previous '>' line
  ? prompt | answer | note en | note pt            recall card (prompt/answer Japanese with readings; notes optional;
                                                   a prompt written "english // português" differs per language)
  + surface~en~pt  or  surface~lemma~en~pt         vocabulary row (word button + meaning)
  * English text | Texto em português              a short note paragraph

A token is  surface~en~pt  or  surface~lemma~en~pt  (lemma = dictionary form with readings).
Every kanji needs a [reading], exactly as the Hugo templates require.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "renshu-src"
OUT = {"en": ROOT / "content" / "renshu", "pt": ROOT / "content-pt-br" / "renshu"}

HAN = "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3005\u3006\u3007"
RUBY = re.compile(r"([%sヶ0-9０-９]+)\[([^\]]+)\]" % HAN)
HAN_RE = re.compile("[%s]" % HAN)
JP_RE = re.compile(r"[぀-ヿ%s]" % HAN)

LEVEL_NAMES = {"en": "Level {L}", "pt": "Nível {L}"}
INTRO = {
    "en": ("Renshū", "My study worksheets, transcribed: read each text through, tap any word, play the sentences and answer the exercises aloud."),
    "pt": ("Renshū", "Minhas folhas de estudo transcritas: leia o texto corrido, toque nas palavras, ouça as frases e responda os exercícios em voz alta."),
}
# Folders that are not worksheet levels: their own name, description and place (first in the list).
SPECIAL = {
    "classicos": {
        "en": ("Classics", "Original Japanese classics, complete and unabridged: tap any word, listen to each passage, open the translation."),
        "pt": ("Clássicos", "Clássicos japoneses no texto original, completos: toque nas palavras, ouça cada trecho e abra a tradução."),
        "weight": 1,
    },
}
LEVEL_DESC = {
    "en": "Japanese practice, level {L}, transcribed sheet by sheet.",
    "pt": "Prática de japonês, nível {L}, transcrito folha por folha.",
}
VOCAB_HEAD = {"en": "| Japanese | Meaning |\n| --- | --- |", "pt": "| Japonês | Significado |\n| --- | --- |"}

errors = []


def check(text, where):
    plain = RUBY.sub(r"\1", text)
    kana = RUBY.sub(r"\2", text)
    if re.search(r"[\[\]]", plain) or HAN_RE.search(kana):
        errors.append(f"{where}: kanji sem leitura ou colchete aberto em {text!r}")


JA_RUN = re.compile(r"(?:[぀-ヿー%s「」『』、。〜～・！？]|\[[぀-ヿー]+\])+" % HAN)


def inline_ja(text):
    """Notes are plain Markdown: wrap Japanese runs (with [readings]) in the ja shortcode so ruby renders."""
    def one(m):
        run = m.group(0)
        if not HAN_RE.search(run):
            return run
        if not HAN_RE.search(RUBY.sub(r"", run)):
            return "{{< ja %s >}}" % q(run)
        # Some kanji have no reading (kanji lists in review notes): wrap only the ones that do.
        return RUBY.sub(lambda r: "{{< ja %s >}}" % q(r.group(0)), run)
    return JA_RUN.sub(one, text)


def q(s):
    """Shortcode argument in double quotes (no ASCII quotes inside)."""
    s = s.replace('"', "”")
    return '"' + s + '"'


def tokens(line, lang, where):
    out = []
    for raw in line.split("|"):
        raw = raw.strip()
        if not raw:
            continue
        parts = [p.strip() for p in raw.split("~")]
        if len(parts) == 3:
            surface, en, pt = parts
            lemma = None
        elif len(parts) == 4:
            surface, lemma, en, pt = parts
        else:
            errors.append(f"{where}: token precisa de 3 ou 4 campos: {raw!r}")
            continue
        check(re.sub(r"\{[^}]*\}$", "", surface.lstrip("*")), where)
        if lemma:
            check(lemma, where)
        gloss = en if lang == "en" else pt
        if not gloss:
            errors.append(f"{where}: glosa vazia em {raw!r}")
        out.append("~".join([surface] + ([lemma] if lemma else []) + [gloss]))
    return "|".join(out)


def split3(rest, n, where):
    parts = [p.strip() for p in rest.split(" | ")]
    if len(parts) < n:
        parts += [""] * (n - len(parts))
    return parts


def sheet_key(code):
    m = re.search(r"(\d+)\s*([a-z]?)", code)
    return (int(m.group(1)), m.group(2)) if m else (9999, code)


def ordered_lines(path):
    """Put sheets in code order (photos are not always in order) and keep the first copy of a repeated sheet."""
    head, chunks, cur = [], [], None
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip().startswith("#"):
            cur = (line.strip()[1:].strip(), [(no, line)])
            chunks.append(cur)
        elif cur is None:
            head.append((no, line))
        else:
            cur[1].append((no, line))
    seen, out = set(), list(head)
    for code, body in sorted(chunks, key=lambda c: sheet_key(c[0])):
        k = re.sub(r"\s+", "", code.lower())
        if k in seen:
            continue
        seen.add(k)
        out.extend(body)
    return out


def convert(path):
    numbered = ordered_lines(path)
    meta = {}
    body = {"en": [], "pt": []}
    pending = None          # tokens line waiting for its translation
    passage = []            # consecutive sentences: one running text, translation underneath
    vocab_open = False
    for no, line in numbered:
        where = f"{path.relative_to(ROOT)}:{no}"
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        if s.startswith("weight:"):
            meta["weight"] = int(s.split(":", 1)[1])
            continue
        if s == "/":
            # Paragraph break: the passage so far becomes its own card.
            if passage:
                flush_passage(passage, body)
            continue
        if s.startswith("title:") or s.startswith("description:"):
            k, v = s.split(":", 1)
            meta[k] = split3(v.strip(), 2, where)
            continue
        tag, rest = s[0], s[1:].strip()
        if tag not in ">=" and passage:
            flush_passage(passage, body)
        if tag != "=" and pending is not None:
            errors.append(f"{where}: linha '>' sem tradução '=' logo abaixo")
            pending = None
        if tag != "+" and vocab_open:
            for L in body:
                body[L].append("")
            vocab_open = False
        if tag == "#":
            for L in body:
                body[L].append(f"\n## {rest}\n")
        elif tag == "@":
            ja, en, pt = split3(rest, 3, where)
            check(ja, where)
            body["en"].append(f"{{{{< ja {q(ja)} >}}}} · *{en}*\n")
            body["pt"].append(f"{{{{< ja {q(ja)} >}}}} · *{pt}*\n")
        elif tag == "!":
            ja, en, pt = split3(rest, 3, where)
            check(ja, where)
            body["en"].append(f"**{{{{< ja {q(ja)} >}}}}** {en}\n")
            body["pt"].append(f"**{{{{< ja {q(ja)} >}}}}** {pt}\n")
        elif tag == ">":
            pending = rest
        elif tag == "=":
            if pending is None:
                errors.append(f"{where}: tradução '=' sem linha '>' antes")
                continue
            en, pt = split3(rest, 2, where)
            passage.append((tokens(pending, "en", where), tokens(pending, "pt", where), en, pt))
            pending = None
        elif tag == "?":
            prompt, answer, nen, npt = split3(rest, 4, where)
            pen, ppt = (prompt.split(" // ", 1) + [prompt])[:2] if " // " in prompt else (prompt, prompt)
            check(prompt, where)
            check(answer, where)
            if not JP_RE.search(answer):
                errors.append(f"{where}: resposta do recall precisa ter japonês")
            for L, note, pr in (("en", nen, pen), ("pt", npt, ppt)):
                check(note, where)
                args = f"{q(pr)} {q(answer)}" + (f" {q(note)}" if note else "")
                body[L].append(f"{{{{< recall {args} >}}}}\n")
        elif tag == "+":
            parts = [p.strip() for p in rest.split("~")]
            if len(parts) == 3:
                surface, en, pt = parts; lemma = None
            elif len(parts) == 4:
                surface, lemma, en, pt = parts
            else:
                errors.append(f"{where}: vocabulário precisa de 3 ou 4 campos"); continue
            check(surface, where)
            if lemma:
                check(lemma, where)
            if not vocab_open:
                for L in body:
                    body[L].append(VOCAB_HEAD[L])
                vocab_open = True
            for L, g in (("en", en), ("pt", pt)):
                w = f"{{{{< w {q(surface)} {q(g)}" + (f" {q(lemma)}" if lemma else "") + " >}}"
                body[L].append(f"| {w} | {g} |")
        elif tag == "*":
            en, pt = split3(rest, 2, where)
            body["en"].append(inline_ja(en) + "\n")
            body["pt"].append(inline_ja(pt) + "\n")
        else:
            errors.append(f"{where}: linha não reconhecida: {s[:40]!r}")
    if pending is not None:
        errors.append(f"{path}: última linha '>' sem tradução")
    if passage:
        flush_passage(passage, body)
    return meta, body


CLOSING = re.compile(r"^[、。，．！？!?」』）)…]+$")
OPENING = re.compile(r"^[「『（(]+$")
PARTICLES = set("は が を に へ と で の も や か ね よ な から まで より さえ でも には では とは へは にも とも のに ので けど だけ ほど など って".split())


def attach_punctuation(line):
    """Punctuation rides on the neighbouring word, as in the story pages, instead of being its own button."""
    words, carry = [], ""   # each word: [star, prefix, surface, suffix, lemma or None, gloss]
    for tok in line.split("|"):
        parts = tok.split("~")
        surface = parts[0]
        bare = surface.lstrip("*")
        if CLOSING.match(bare) and words:
            words[-1][3] += bare
        elif bare in PARTICLES and words and not words[-1][3] and len(parts) == 2:
            # A particle joins the word before it, like 川[かわ]へ in the stories: one phrase, one button.
            w = words[-1]
            if w[4] is None:
                w[4] = w[2]
            w[2] += bare
            w[5] += " (" + parts[-1].strip("()") + ")"
        elif OPENING.match(bare):
            carry += bare
        else:
            lemma = parts[1] if len(parts) == 3 else None
            words.append(["*" if surface.startswith("*") else "", carry, bare, "", lemma, parts[-1]])
            carry = ""
    out = []
    for star, pre, bare, post, lemma, gloss in words:
        if (pre or post) and lemma is None:
            lemma = bare            # the dictionary word stays without the punctuation
        out.append("~".join([star + pre + bare + post] + ([lemma] if lemma else []) + [gloss]))
    return "|".join(out)


def flush_passage(passage, body):
    """Running text first (word buttons, Listen beside each sentence), the translation underneath."""
    for i, L in enumerate(("en", "pt")):
        lines = "\n".join(attach_punctuation(p[i]) for p in passage)
        trans = "\n".join(p[2 + i] for p in passage)
        body[L].append("{{< passage >}}\n" + lines + "\n---\n" + trans + "\n{{< /passage >}}\n")
    passage.clear()


def front(title, desc, weight):
    t = title.replace('"', "”"); d = desc.replace('"', "”")
    return f'---\ntitle: "{t}"\ndescription: "{d}"\nweight: {weight}\n---\n'


def main():
    if not SRC.is_dir():
        sys.exit(f"sem fontes em {SRC}")
    written = 0
    for L, out in OUT.items():
        out.mkdir(parents=True, exist_ok=True)
        title, desc = INTRO[L]
        (out / "_index.md").write_text(front(title, desc, 3), encoding="utf-8")
    for lvl_dir in sorted(p for p in SRC.iterdir() if p.is_dir()):
        lvl = lvl_dir.name
        LV = lvl.upper()
        order = (ord(LV[0]) - ord("A") + 1) * 10 + (len(LV) - 1)
        for L, out in OUT.items():
            d = out / lvl
            d.mkdir(parents=True, exist_ok=True)
            if lvl in SPECIAL:
                name, desc = SPECIAL[lvl][L]
                (d / "_index.md").write_text(front(name, desc, SPECIAL[lvl]["weight"]), encoding="utf-8")
            else:
                (d / "_index.md").write_text(front(LEVEL_NAMES[L].format(L=LV), LEVEL_DESC[L].format(L=LV), order), encoding="utf-8")
        for src in sorted(lvl_dir.glob("*.txt")):
            meta, body = convert(src)
            m = re.search(r"(\d+)$", src.stem)
            weight = meta.get("weight") or (int(m.group(1)) if m else 999)
            default_title = f"{LV} {weight}–{weight + 9}" if m else src.stem
            for i, L in enumerate(("en", "pt")):
                title = (meta.get("title") or [default_title, default_title])[i] or default_title
                desc = (meta.get("description") or ["", ""])[i]
                text = front(title, desc, weight) + "\n".join(body[L]).replace("\n\n\n", "\n\n") + "\n"
                (OUT[L] / lvl / f"{src.stem}.md").write_text(text, encoding="utf-8")
                written += 1
    if errors:
        print("\n".join(errors))
        sys.exit(f"{len(errors)} erro(s)")
    print(f"ok: {written} páginas")


if __name__ == "__main__":
    main()
