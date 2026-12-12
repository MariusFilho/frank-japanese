import { assetURL } from './asset-url.mjs';

const path = assetURL('examples', './word-examples.json');
let request;

export function loadWordExamples() {
  request ??= fetch(path).then(response => {
    if (!response.ok) throw new Error('Could not load word examples.');
    return response.json();
  }).catch(error => {
    request = undefined;
    throw error;
  });
  return request;
}

// Each catalog row is [japanese with [readings], english, portuguese, highlighted text].
// Sense rules pick the examples whose keywords match the gloss on the clicked word.
export function examplesFor(catalog, headword, gloss, surface, lang = 'en') {
  const meaning = (gloss || '').toLowerCase();
  const pt = lang.toLowerCase().startsWith('pt');
  const rules = Object.hasOwn(catalog.senses, headword) ? catalog.senses[headword] : [];
  const match = rules.find(rule =>
    rule.match.some(keyword => meaning.includes(keyword.toLowerCase())) &&
    !rule.exclude?.some(keyword => meaning.includes(keyword.toLowerCase()))
  );
  const examples = match?.examples ?? (Object.hasOwn(catalog.words, headword) ? catalog.words[headword] : []);
  return [...examples]
    .sort((a, b) => Number(b[3] === surface) - Number(a[3] === surface))
    .map(([japanese, en, ptText, target]) => [japanese, pt ? ptText : en, target]);
}
