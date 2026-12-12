// Text such as 桃[もも]を食[た]べる carries its own furigana.
const reading = /([\p{Script=Han}々〆ヶ0-9０-９]+)\[([^\]]+)\]/gu;

export function plainText(text) {
  return text.replace(reading, '$1');
}

export function kanaText(text) {
  return text.replace(reading, '$2');
}

// Split into [base, reading] pairs; reading is empty for text without furigana.
export function rubySegments(text) {
  const segments = [];
  let last = 0;
  for (const match of text.matchAll(reading)) {
    if (match.index > last) segments.push([text.slice(last, match.index), '']);
    segments.push([match[1], match[2]]);
    last = match.index + match[0].length;
  }
  if (last < text.length) segments.push([text.slice(last), '']);
  return segments;
}

export function rubyNodes(text, documentRef = globalThis.document) {
  return rubySegments(text).map(([base, kana]) => {
    if (!kana) return documentRef.createTextNode(base);
    const ruby = documentRef.createElement('ruby');
    const rt = documentRef.createElement('rt');
    rt.textContent = kana;
    ruby.append(base, rt);
    return ruby;
  });
}
