import { test } from 'node:test';
import assert from 'node:assert/strict';
import { moraHint, pronunciation, toHiragana } from '../static/pronunciation.mjs';
import { kanaText, plainText, rubySegments } from '../static/ruby.mjs';

test('reads katakana through the same mora rules as hiragana', () => {
  assert.equal(toHiragana('カタカナ'), 'かたかな');
  assert.equal(moraHint('コーヒー'), 'koh-hii');
  assert.equal(moraHint('コンビニ'), 'ko-m-bi-ni');
});

test('marks small っ pauses, glides, moraic ん and long vowels', () => {
  assert.equal(moraHint('きって'), 'ki-t-te');
  assert.equal(moraHint('きっぷ'), 'ki-p-pu');
  assert.equal(moraHint('まっちゃ'), 'ma-t-cha');
  assert.equal(moraHint('いっしょ'), 'i-s-sho');
  assert.equal(moraHint('しんぶん'), 'shi-m-bu-n');
  assert.equal(moraHint('おばあさん'), 'o-bah-sa-n');
  assert.equal(moraHint('おじいさん'), 'o-jii-sa-n');
  assert.equal(moraHint('びょういん'), 'byoh-i-n');
});

test('uses the spoken particle on the clicked form', () => {
  assert.deepEqual(pronunciation('桃太郎は', 'ももたろうわ'), { kana: 'ももたろうわ', hint: 'mo-mo-ta-roh-wa' });
  assert.deepEqual(pronunciation('山へ', 'やまえ'), { kana: 'やまえ', hint: 'ya-ma-e' });
});

test('keeps sentence punctuation as pauses', () => {
  assert.equal(moraHint('はい、そうです。'), 'ha-i, soh-de-su.');
});

test('splits furigana markup into display, plain and kana text', () => {
  const text = '大[おお]きな桃[もも]が流[なが]れてきました。';
  assert.equal(plainText(text), '大きな桃が流れてきました。');
  assert.equal(kanaText(text), 'おおきなももがながれてきました。');
  assert.deepEqual(rubySegments('鬼[おに]ヶ[が]島[しま]へ'), [['鬼', 'おに'], ['ヶ', 'が'], ['島', 'しま'], ['へ', '']]);
});
