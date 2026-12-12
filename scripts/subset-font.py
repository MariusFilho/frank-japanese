"""Subset Noto Sans JP to the characters the site uses (static/fonts/noto-jp.woff2).

Usage:
    hugo --minify
    python3 scripts/subset-font.py

The full variable font lives in fonts/NotoSansJP-VF.woff2 (SIL Open Font
License, static/fonts/OFL-notosansjp.txt). The subset keeps every hiragana,
katakana, Japanese punctuation and Latin character, plus each kanji found in
the built pages and the generated popup data. Run it again after adding
content with new kanji.
"""

import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
ALWAYS = "U+0020-007E,U+00A0-00FF,U+2010-2027,U+2190-2193,U+3000-30FF,U+31F0-31FF,U+FF01-FF9F"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "public")
    args = parser.parse_args()

    text = set()
    sources = [*args.site.rglob("*.html"), ROOT / "static/word-examples.json", ROOT / "static/kanji-data.mjs"]
    for source in sources:
        text.update(source.read_text(encoding="utf-8"))
    characters = "".join(sorted(char for char in text if ord(char) > 0xFF))
    output = ROOT / "static/fonts/noto-jp.woff2"
    subprocess.run([
        "pyftsubset", ROOT / "fonts/NotoSansJP-VF.woff2", f"--unicodes={ALWAYS}", f"--text={characters}",
        "--flavor=woff2", "--layout-features=*", f"--output-file={output}",
    ], check=True)
    print(f"Wrote {output.relative_to(ROOT)} ({output.stat().st_size // 1024} KB, {len(characters)} characters)")


if __name__ == "__main__":
    main()
