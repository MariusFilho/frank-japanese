import { test } from 'node:test';
import assert from 'node:assert/strict';
import { decode, encode, matches, remember, storageKey, vocabulary, wordKey } from '../static/vocabulary-store.mjs';

function memoryStorage() {
  const state = new Map();
  return {
    getItem: key => state.get(key) ?? null,
    setItem: (key, value) => state.set(key, value),
  };
}

test('normalizes Japanese words and surrounding whitespace without stripping dakuten', () => {
  assert.equal(wordKey('  がっこう  '), 'がっこう');
  assert.equal(wordKey('お爺さん   と   お婆さん'), 'お爺さん と お婆さん');
});

test('serializes distinct meanings across EN and PT-BR and ignores duplicate saves', () => {
  const words = new Map();
  remember(words, '橋', 'bridge');
  remember(words, '橋', 'ponte');
  remember(words, ' 橋 ', 'bridge');
  assert.deepEqual(decode(encode(words)), new Map([['橋', ['bridge', 'ponte']]]));
});

test('handles malformed, primitive, and suspicious values safely as data', () => {
  for (const bad of ['{', 'null', '123', '{}', '[null, {"word":"犬", "meanings":[3]}]']) {
    assert.deepEqual(decode(bad), new Map());
  }
  assert.deepEqual(decode('[{"word":"__proto__","meanings":["literal"]}]'), new Map([['__proto__', ['literal']]]));
});

test('searches Japanese headwords and English/Portuguese accented glosses without confusing が and か', () => {
  const entries = decode('[{"word":"心","meanings":["heart","coração"]},{"word":"学校","meanings":["school","escola"]},{"word":"が","meanings":["subject particle"]},{"word":"か","meanings":["question particle"]}]');
  assert.deepEqual(matches(entries, ' CORACAO ').map(([word]) => word), ['心']);
  assert.deepEqual(matches(entries, 'coração').map(([word]) => word), ['心']);
  assert.deepEqual(matches(entries, 'が').map(([word]) => word), ['が']);
  assert.deepEqual(matches(entries, 'か').map(([word]) => word), ['か']);
});

test('persists across page loads and keeps current session words if localStorage is blocked', () => {
  const storage = memoryStorage();
  const first = vocabulary(storage);
  const second = vocabulary(storage);
  assert.equal(first.save('家', 'house'), true);
  assert.equal(second.save('山', 'montanha'), true);
  first.refresh();
  assert.deepEqual(first.entries, new Map([['家', ['house']], ['山', ['montanha']]]));
  first.remove('家');
  assert.deepEqual(decode(storage.getItem(storageKey)), new Map([['山', ['montanha']]]));

  const blocked = vocabulary({
    getItem() { throw Error('blocked'); },
    setItem() { throw Error('blocked'); },
  });
  assert.equal(blocked.save('水', 'water'), false);
  assert.deepEqual(blocked.entries, new Map([['水', ['water']]]));
});
