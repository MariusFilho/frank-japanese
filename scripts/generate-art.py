"""Generate the site's illustrations with Gemini image models.

Usage: GEMINI_API_KEY=... python scripts/generate-art.py [name ...] [--force]
Writes static/art/<name>.webp from the briefs in data/art.json.
"""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import time
import urllib.request

from PIL import Image

MODEL = "gemini-3-pro-image"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SIZE = (850, 703)


def request_image(prompt, ratio):
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": ratio}},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"],
    })
    with urllib.request.urlopen(req, timeout=300) as response:
        data = json.load(response)
    for part in data["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            return base64.b64decode(part["inlineData"]["data"])
    raise ValueError("No image in response")


def fit(image, size):
    width, height = size
    scale = max(width / image.width, height / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def generate(name, spec, catalog, output):
    era = catalog["era"][spec.get("era", "folk")]
    prompt = f"{spec['prompt']} {era}\n\n{catalog['style']}"
    for attempt in range(4):
        try:
            raw = request_image(prompt, spec.get("ratio", "5:4"))
            image = fit(Image.open(io.BytesIO(raw)).convert("RGB"), tuple(spec.get("size", DEFAULT_SIZE)))
            image.save(output / f"{name}.webp", "WEBP", quality=80, method=6)
            return f"{name}: ok"
        except Exception as error:  # noqa: BLE001 - retry transient API failures
            last = error
            time.sleep(5 * (attempt + 1))
    return f"{name}: FAILED {last}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "data/art.json").read_text(encoding="utf-8"))
    output = ROOT / "static/art"
    output.mkdir(parents=True, exist_ok=True)
    names = args.names or list(catalog["images"])
    todo = [n for n in names if args.force or not (output / f"{n}.webp").exists()]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(lambda n: generate(n, catalog["images"][n], catalog, output), todo):
            print(line, flush=True)


if __name__ == "__main__":
    main()
