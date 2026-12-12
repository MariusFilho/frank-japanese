import { playJapanese, stopJapanese } from './japanese-audio.mjs';
import { kanjiDetails } from './kanji-data.mjs';
import { pronunciation } from './pronunciation.mjs';
import { plainText, rubySegments } from './ruby.mjs';
import { language, ui } from './ui-language.mjs';
import { particleBreakdown } from './particles.mjs';
import { examplesFor, loadWordExamples } from './word-examples.mjs';
import { matches, storageKey, vocabulary, wordKey } from './vocabulary-store.mjs';

const furiganaKey = 'frank-japanese.furigana';
const lineHintsKey = 'frank-japanese.line-hints';

let storage;
try { storage = window.localStorage; } catch { /* The vocabulary store can work in memory. */ }

const root = document.documentElement;

// A page-wide switch saved in localStorage as 'on' or 'off'. While it is not
// at its default, <html> carries the choice, e.g. data-furigana="off", so CSS
// and the inline script in head-end.html can apply it before the first paint.
function pageSetting(key, attribute, selector, defaultOn) {
  const buttons = [...document.querySelectorAll(selector)];
  const isOn = () => (attribute in root.dataset ? root.dataset[attribute] === 'on' : defaultOn);
  const apply = on => {
    if (on === defaultOn) delete root.dataset[attribute];
    else root.dataset[attribute] = on ? 'on' : 'off';
    for (const button of buttons) button.setAttribute('aria-pressed', String(on));
  };
  const sync = () => {
    let saved;
    try { saved = storage?.getItem(key); } catch { saved = undefined; }
    if (saved === 'on' || saved === 'off') apply(saved === 'on');
    else if (saved === null) apply(defaultOn); // Nothing saved, or the storage was cleared.
    else apply(isOn()); // Storage is unavailable: keep this page's setting.
  };
  for (const button of buttons) {
    button.addEventListener('click', () => {
      const on = !isOn();
      apply(on);
      try { storage?.setItem(key, on ? 'on' : 'off'); } catch { /* Applies to this page only. */ }
    });
  }
  sync();
  return sync;
}
const syncFurigana = pageSetting(furiganaKey, 'furigana', '[data-furigana-toggle]', true);
const syncLineHints = pageSetting(lineHintsKey, 'lineHints', '[data-line-hint-toggle]', false);

const store = vocabulary(storage);
const buttons = [...document.querySelectorAll('button[data-word]')];
const passages = [...document.querySelectorAll('audio[data-passage]')];

function speak(text, status, library) {
  for (const passage of passages) passage.pause();
  playJapanese(text, status, library);
}

const notebook = document.querySelector('[data-notebook]');
const results = notebook?.querySelector('[data-entries]');
const filter = notebook?.querySelector('[data-filter]');
const notice = document.createElement('p');
notice.setAttribute('role', 'status');
notice.hidden = true;
notebook?.prepend(notice);

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

// Show the spoken kana only when it differs from what is written.
function writePronunciation(hint, reading, written) {
  if (reading.kana.replace(/\s+/gu, '') === written.replace(/[\s。、！？.,!?]+/gu, '')) {
    hint.textContent = reading.hint;
    return;
  }
  const kana = element('span', '[' + reading.kana + ']');
  kana.lang = 'ja';
  hint.replaceChildren(kana, document.createTextNode(' · ' + reading.hint));
}

function audioControls(label = ui.listen) {
  const controls = element('div');
  controls.className = 'pronunciation-controls';
  const listen = element('button', label);
  listen.className = 'audio';
  listen.type = 'button';
  const status = element('p');
  status.className = 'sound-status';
  status.setAttribute('role', 'status');
  controls.append(listen, status);
  return { controls, listen, status };
}

// Render text with [readings] as ruby, wrapping the part that matches `target` in <mark>.
function rubyLine(text, target) {
  const plain = plainText(text);
  const start = target ? plain.indexOf(target) : -1;
  const end = start + (target?.length ?? 0);
  const nodes = [];
  let offset = 0;
  let mark;
  const place = (node, from, to) => {
    if (start >= 0 && from < end && to > start) {
      if (!mark) {
        mark = element('mark');
        nodes.push(mark);
      }
      mark.append(node);
    } else {
      mark = undefined;
      nodes.push(node);
    }
  };
  for (const [base, kana] of rubySegments(text)) {
    if (kana) {
      const ruby = element('ruby', base);
      ruby.append(element('rt', kana));
      place(ruby, offset, offset + base.length);
      offset += base.length;
      continue;
    }
    const cuts = [0, base.length, start - offset, end - offset]
      .filter(cut => cut >= 0 && cut <= base.length)
      .sort((a, b) => a - b);
    for (let i = 0; i < cuts.length - 1; i++) {
      if (cuts[i] === cuts[i + 1]) continue;
      place(document.createTextNode(base.slice(cuts[i], cuts[i + 1])), offset + cuts[i], offset + cuts[i + 1]);
    }
    offset += base.length;
  }
  return nodes;
}

function kanjiCards(list) {
  return list.map(info => {
    const item = element('li');
    item.className = 'kanji-card';
    const glyph = element('span', info.char);
    glyph.className = 'kanji-glyph';
    glyph.lang = 'ja';
    const body = element('div');
    body.className = 'kanji-meta';
    const details = [];
    if (info.radical) details.push(`${ui.radical}: ${info.radical}${info.radicalMeaning ? ` (${info.radicalMeaning})` : ''}`);
    if (info.parts.length) details.push(`${ui.parts}: ${info.parts.join(' ')}`);
    const readings = [];
    if (info.on) readings.push(`${ui.onReading}: ${info.on}`);
    if (info.kun) readings.push(`${ui.kunReading}: ${info.kun}`);
    body.append(element('strong', info.meaning), element('p', details.join(' · ')));
    if (readings.length) {
      const line = element('p', readings.join(' · '));
      line.lang = 'ja';
      body.append(line);
    }
    item.append(glyph, body);
    return item;
  });
}

function exampleRow([japanese, translation, target], number) {
  const plain = plainText(japanese);
  const row = element('li');
  const line = element('p');
  line.className = 'word-example-japanese';
  line.lang = 'ja';
  line.append(...rubyLine(japanese, target));
  const meaning = element('p', translation);
  meaning.className = 'word-example-translation';
  const hint = element('p');
  hint.className = 'pronunciation-hint';
  writePronunciation(hint, pronunciation(plain), plain);
  const sound = audioControls(ui.listenPhrase);
  sound.listen.setAttribute('aria-label', `${ui.listenExample} ${number}`);
  sound.listen.addEventListener('click', () => speak(plain, sound.status, 'examples'));
  row.append(line, meaning, hint, sound.controls);
  return row;
}

function syncHighlights() {
  for (const button of buttons) {
    const saved = store.entries.has(wordKey(button.dataset.word));
    button.classList.toggle('is-saved', saved);
    if (saved) button.setAttribute('aria-label', `${button.dataset.surface}, ${ui.savedWord}`);
    else button.removeAttribute('aria-label');
  }
}

function renderNotebook(focusIndex) {
  if (!notebook) return;
  const entries = matches(store.entries, filter.value);
  notebook.querySelector('[data-empty]').hidden = store.entries.size > 0;
  notebook.querySelector('[data-filter-box]').hidden = store.entries.size === 0;
  notebook.querySelector('[data-no-results]').hidden = entries.length > 0 || store.entries.size === 0;
  const open = new Set([...results.querySelectorAll('details[open]')].map(node => node.dataset.entry));
  const items = entries.map(([word, meanings], index) => {
    const item = element('li');
    const header = element('header');
    const heading = element('h2', word);
    heading.lang = 'ja';
    const remove = element('button', ui.remove);
    remove.type = 'button';
    remove.setAttribute('aria-label', `${ui.remove} ${word}`);
    remove.addEventListener('click', () => {
      const persisted = store.remove(word);
      notice.textContent = persisted ? ui.removed(word) : ui.storageUnavailable;
      notice.hidden = false;
      syncHighlights();
      renderNotebook(index);
    });
    header.append(heading, remove);
    const hint = element('p');
    hint.className = 'pronunciation-hint';
    writePronunciation(hint, pronunciation(word), word);
    const sound = audioControls();
    sound.listen.addEventListener('click', () => speak(word, sound.status));
    const reveal = element('details');
    reveal.dataset.entry = word;
    reveal.open = open.has(word);
    reveal.append(element('summary', ui.showMeaning), ...meanings.map(meaning => element('p', meaning)));
    item.append(header, hint, sound.controls, reveal);
    const kanji = kanjiDetails(word, language);
    if (kanji.length) {
      const list = element('ul');
      list.className = 'kanji-list notebook-kanji';
      list.append(...kanjiCards(kanji));
      reveal.append(list);
    }
    return item;
  });
  results.replaceChildren(...items);
  if (focusIndex !== undefined) {
    const controls = results.querySelectorAll('header button');
    const target = controls[Math.min(focusIndex, controls.length - 1)] ??
      (filter.offsetParent ? filter : notebook.querySelector('[data-empty]'));
    if (target.matches('p')) target.tabIndex = -1;
    target.focus();
  }
}

let activeWord;
let dialog;
let updateSave;
if (buttons.length) {
  dialog = element('dialog');
  dialog.className = 'word-dialog';
  dialog.setAttribute('aria-labelledby', 'word-dialog-title');
  dialog.setAttribute('aria-describedby', 'word-dialog-pronunciation word-dialog-definition');

  const title = element('h2');
  title.id = 'word-dialog-title';
  title.lang = 'ja';
  const lemmaLine = element('p');
  lemmaLine.className = 'word-lemma';
  const hint = element('p');
  hint.className = 'pronunciation-hint';
  hint.id = 'word-dialog-pronunciation';
  const definition = element('p');
  definition.id = 'word-dialog-definition';
  const audio = audioControls();
  audio.listen.addEventListener('click', () => speak(activeWord.dataset.key || activeWord.dataset.surface, audio.status));

  const kanjiSection = element('section');
  kanjiSection.className = 'word-kanji';
  const kanjiHeading = element('h3', ui.kanjiInside);
  kanjiHeading.id = 'word-kanji-heading';
  kanjiSection.setAttribute('aria-labelledby', kanjiHeading.id);
  const kanjiList = element('ul');
  kanjiList.className = 'kanji-list';
  kanjiSection.append(kanjiHeading, kanjiList);

  const exampleSection = element('section');
  exampleSection.className = 'word-examples';
  const exampleHeading = element('h3', ui.inUse);
  exampleHeading.id = 'word-examples-heading';
  exampleSection.setAttribute('aria-labelledby', exampleHeading.id);
  const exampleStatus = element('p');
  exampleStatus.setAttribute('role', 'status');
  const exampleList = element('ul');
  exampleSection.append(exampleHeading, exampleStatus, exampleList);

  async function showExamples(button) {
    exampleStatus.textContent = ui.loadingExamples;
    exampleStatus.hidden = false;
    exampleList.replaceChildren();
    try {
      const catalog = await loadWordExamples();
      if (activeWord !== button || !dialog.open) return;
      const examples = examplesFor(catalog, button.dataset.word, button.dataset.gloss, button.dataset.surface, language);
      exampleList.replaceChildren(...examples.map((example, index) => exampleRow(example, index + 1)));
      exampleStatus.hidden = examples.length > 0;
      exampleStatus.textContent = examples.length ? '' : ui.noExamples;
    } catch {
      if (activeWord === button && dialog.open) exampleStatus.textContent = ui.examplesUnavailable;
    }
  }

  const info = element('p');
  info.setAttribute('role', 'status');
  info.hidden = true;
  const close = element('button', '×');
  close.type = 'button';
  close.className = 'dialog-close';
  close.setAttribute('aria-label', ui.closeWord);
  close.autofocus = true;
  close.addEventListener('click', () => dialog.close());

  const save = element('button', ui.saveWord);
  save.type = 'button';
  save.className = 'action';
  updateSave = () => {
    const meanings = store.entries.get(wordKey(activeWord.dataset.word)) ?? [];
    save.disabled = meanings.includes(activeWord.dataset.gloss);
    save.textContent = save.disabled ? ui.saved : meanings.length ? ui.saveMeaning : ui.saveWord;
  };
  save.addEventListener('click', () => {
    const persisted = store.save(activeWord.dataset.word, activeWord.dataset.gloss);
    info.textContent = persisted ? ui.added : ui.pageOnly;
    info.hidden = false;
    syncHighlights();
    renderNotebook();
    updateSave();
    close.focus();
  });

  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => activeWord?.focus());
  dialog.append(close, title, lemmaLine, hint, definition, audio.controls, info, save, kanjiSection, exampleSection);
  document.body.append(dialog);

  for (const button of buttons) {
    button.addEventListener('click', () => {
      activeWord = button;
      const { surface, word, spoken, gloss, key } = button.dataset;
      title.replaceChildren(...button.cloneNode(true).childNodes);
      lemmaLine.hidden = !word || word === surface;
      if (!lemmaLine.hidden) {
        const lemma = element('span', word);
        lemma.lang = 'ja';
        lemmaLine.replaceChildren(document.createTextNode(ui.dictionaryForm), lemma);
        for (const { particle, meaning } of particleBreakdown(surface, word, language)) {
          const mark = element('span', particle);
          mark.lang = 'ja';
          const note = element('span', ` (${meaning})`);
          note.className = 'particle-meaning';
          lemmaLine.append(' + ', mark, note);
        }
      }
      writePronunciation(hint, pronunciation(key || surface, spoken), surface);
      audio.status.textContent = '';
      definition.textContent = gloss;
      info.hidden = true;
      const kanji = kanjiDetails(surface + word, language);
      kanjiSection.hidden = kanji.length === 0;
      kanjiList.replaceChildren(...kanjiCards(kanji));
      updateSave();
      dialog.scrollTop = 0;
      dialog.showModal();
      showExamples(button);
    });
  }
}

function refresh() {
  store.refresh();
  syncHighlights();
  renderNotebook();
  syncFurigana();
  syncLineHints();
  if (dialog?.open) updateSave();
}
window.addEventListener('storage', event => {
  if (event.key === storageKey || event.key === furiganaKey || event.key === lineHintsKey || event.key === null) refresh();
});
window.addEventListener('pageshow', event => {
  if (event.persisted) refresh();
});
filter?.addEventListener('input', () => renderNotebook());
syncHighlights();
renderNotebook();

for (const hintNode of document.querySelectorAll('[data-phrase-pronunciation]')) {
  const phrase = hintNode.dataset.phrasePronunciation;
  writePronunciation(hintNode, pronunciation(phrase), phrase);
}

for (const hintNode of document.querySelectorAll('[data-line-pronunciation]')) {
  // One span per spoken phrase, so a narrow screen wraps between phrases, not inside one.
  const phrases = pronunciation(hintNode.dataset.linePronunciation).hint.split(' ');
  phrases.forEach((phrase, index) => {
    if (index > 0) hintNode.append(' ');
    hintNode.append(element('span', phrase));
  });
}

for (const button of document.querySelectorAll('[data-say]')) {
  const status = button.parentElement.querySelector('[role=status]');
  button.addEventListener('click', () => speak(button.dataset.say, status, button.dataset.audioLibrary));
}

for (const passage of passages) {
  passage.addEventListener('play', () => {
    stopJapanese();
    for (const other of passages) {
      if (other !== passage) other.pause();
    }
  });
}
