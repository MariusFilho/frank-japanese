import { spokenJapanese } from './spoken-japanese.mjs';

// Ear-first hints count one beat per mora: 桃太郎は → mo-mo-ta-roh-wa, 切手 → ki-t-te.
// The site build stores VOICEVOX readings for every word and phrase in spoken-japanese.mjs.
// The rules below cover text that was not in the build.

const digraphs = new Map(Object.entries({
  きゃ: 'kya', きゅ: 'kyu', きょ: 'kyo', ぎゃ: 'gya', ぎゅ: 'gyu', ぎょ: 'gyo',
  しゃ: 'sha', しゅ: 'shu', しょ: 'sho', しぇ: 'she', じゃ: 'ja', じゅ: 'ju', じょ: 'jo', じぇ: 'je',
  ちゃ: 'cha', ちゅ: 'chu', ちょ: 'cho', ちぇ: 'che', にゃ: 'nya', にゅ: 'nyu', にょ: 'nyo',
  ひゃ: 'hya', ひゅ: 'hyu', ひょ: 'hyo', びゃ: 'bya', びゅ: 'byu', びょ: 'byo',
  ぴゃ: 'pya', ぴゅ: 'pyu', ぴょ: 'pyo', みゃ: 'mya', みゅ: 'myu', みょ: 'myo',
  りゃ: 'rya', りゅ: 'ryu', りょ: 'ryo', てぃ: 'ti', でぃ: 'di', とぅ: 'tu', どぅ: 'du',
  ふぁ: 'fa', ふぃ: 'fi', ふぇ: 'fe', ふぉ: 'fo', うぃ: 'wi', うぇ: 'we', うぉ: 'wo',
  ゔぁ: 'va', ゔぃ: 'vi', ゔぇ: 've', ゔぉ: 'vo',
}));

const monographs = new Map(Object.entries({
  あ: 'a', い: 'i', う: 'u', え: 'e', お: 'o', か: 'ka', き: 'ki', く: 'ku', け: 'ke', こ: 'ko',
  が: 'ga', ぎ: 'gi', ぐ: 'gu', げ: 'ge', ご: 'go', さ: 'sa', し: 'shi', す: 'su', せ: 'se', そ: 'so',
  ざ: 'za', じ: 'ji', ず: 'zu', ぜ: 'ze', ぞ: 'zo', た: 'ta', ち: 'chi', つ: 'tsu', て: 'te', と: 'to',
  だ: 'da', ぢ: 'ji', づ: 'zu', で: 'de', ど: 'do', な: 'na', に: 'ni', ぬ: 'nu', ね: 'ne', の: 'no',
  は: 'ha', ひ: 'hi', ふ: 'fu', へ: 'he', ほ: 'ho', ば: 'ba', び: 'bi', ぶ: 'bu', べ: 'be', ぼ: 'bo',
  ぱ: 'pa', ぴ: 'pi', ぷ: 'pu', ぺ: 'pe', ぽ: 'po', ま: 'ma', み: 'mi', む: 'mu', め: 'me', も: 'mo',
  や: 'ya', ゆ: 'yu', よ: 'yo', ら: 'ra', り: 'ri', る: 'ru', れ: 're', ろ: 'ro',
  わ: 'wa', ゐ: 'i', ゑ: 'e', を: 'o', ゔ: 'vu',
  ぁ: 'a', ぃ: 'i', ぅ: 'u', ぇ: 'e', ぉ: 'o', ゃ: 'ya', ゅ: 'yu', ょ: 'yo', ゎ: 'wa',
}));

const stretched = { a: 'ah', i: 'ii', u: 'uu', e: 'eh', o: 'oh' };

export function toHiragana(text) {
  return [...text].map(ch => {
    const code = ch.codePointAt(0);
    return code >= 0x30A1 && code <= 0x30F6 ? String.fromCodePoint(code - 0x60) : ch;
  }).join('');
}

function vowelOf(beat) {
  return /[aeiou]$/u.exec(beat)?.[0] ?? '';
}

function isLong(previous, kana) {
  const vowel = vowelOf(previous);
  if (!vowel || /h$|(ii|uu)$/u.test(previous)) return false;
  return kana === 'ー' || monographs.get(kana) === vowel ||
    (vowel === 'o' && kana === 'う') || (vowel === 'e' && kana === 'い');
}

function hintWord(chunk) {
  const units = [];
  for (let i = 0; i < chunk.length; i++) {
    const pair = chunk.slice(i, i + 2);
    if (digraphs.has(pair)) {
      units.push(pair);
      i++;
    } else {
      units.push(chunk[i]);
    }
  }
  const beats = [];
  units.forEach((kana, i) => {
    const next = digraphs.get(units[i + 1]) ?? monographs.get(units[i + 1]) ?? '';
    const previous = beats.at(-1) ?? '';
    if (kana === 'っ') {
      beats.push(/^(ch|ts)/u.test(next) ? 't' : next.startsWith('sh') ? 's' : next[0] ?? 't');
    } else if (kana === 'ん') {
      beats.push(/^[bmp]/u.test(next) ? 'm' : 'n');
    } else if (isLong(previous, kana)) {
      beats[beats.length - 1] = previous.slice(0, -1) + stretched[vowelOf(previous)];
    } else {
      beats.push(digraphs.get(kana) ?? monographs.get(kana) ?? kana);
    }
  });
  return beats.join('-');
}

export function moraHint(kana) {
  return toHiragana(kana.normalize('NFC'))
    .replace(/[ぁ-ゖー]+/gu, hintWord)
    .replace(/[、，]/gu, ', ')
    .replace(/[。．]/gu, '.')
    .replace(/[？]/gu, '?')
    .replace(/[！]/gu, '!')
    .replace(/[「」『』（）・…]/gu, '')
    .replace(/\s+/gu, ' ')
    .replace(/ ([,.?!])/gu, '$1')
    .trim();
}

export function pronunciation(text, spoken) {
  const written = text.normalize('NFC').trim().replace(/\s+/gu, '');
  if (Object.hasOwn(spokenJapanese, written)) {
    const [kana, hint] = spokenJapanese[written];
    return { kana, hint };
  }
  const kana = (spoken || toHiragana(written.replace(/\{[^}]*\}$/u, ''))).normalize('NFC');
  return { kana, hint: moraHint(kana) };
}
