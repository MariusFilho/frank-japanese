import { test } from 'node:test';
import assert from 'node:assert/strict';
import { examplesFor } from '../static/word-examples.mjs';

const catalog = {
  words: {
    '桃': [
      ['大きな桃が流れてきました。', 'A big peach came floating down.', 'Um pêssego grande veio flutuando.', '桃', 'site'],
      ['甘い桃を食べました。', 'I ate a sweet peach.', 'Comi um pêssego doce.', '桃', 'site'],
    ],
  },
  senses: {
    '橋': [
      {
        match: ['bridge', 'ponte'],
        examples: [
          ['川の橋を渡ります。', 'I cross the river bridge.', 'Atravesso a ponte do rio.', '橋', 'site'],
          ['木の橋があります。', 'There is a wooden bridge.', 'Há uma ponte de madeira.', '木の橋', 'site'],
        ],
      },
    ],
  },
};

test('returns English or Brazilian Portuguese translations based on language', () => {
  const en = examplesFor(catalog, '桃', 'peach', '桃', 'en');
  const pt = examplesFor(catalog, '桃', 'pêssego', '桃', 'pt-BR');
  assert.equal(en[0][1], 'A big peach came floating down.');
  assert.equal(pt[0][1], 'Um pêssego grande veio flutuando.');
});

test('prioritizes examples matching the clicked surface form', () => {
  const pt = examplesFor(catalog, '橋', 'ponte', '木の橋', 'pt-br');
  assert.equal(pt[0][0], '木の橋があります。');
});
