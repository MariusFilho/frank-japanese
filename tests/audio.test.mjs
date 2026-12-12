import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readClip } from '../static/japanese-audio.mjs';

const directory = new URL('https://example.org/frank-japanese/audio/');
const position = ['test.bin', 2, 3];

test('requests only the selected clip with an HTTP range', async () => {
  const controller = new AbortController();
  const clip = await readClip(directory, position, controller.signal, async (url, init) => {
    assert.equal(url.href, 'https://example.org/frank-japanese/audio/test.bin');
    assert.equal(init.headers.Range, 'bytes=2-4');
    assert.equal(init.signal, controller.signal);
    return new Response(new Uint8Array([2, 3, 4]), { status: 206 });
  });
  assert.deepEqual([...new Uint8Array(clip)], [2, 3, 4]);
});

test('extracts the clip from the full pack on servers without range support', async () => {
  const request = async () => new Response(new Uint8Array([0, 1, 2, 3, 4, 5]));
  const clip = await readClip(directory, position, undefined, request);
  assert.deepEqual([...new Uint8Array(clip)], [2, 3, 4]);
});

test('rejects failed and truncated audio responses', async () => {
  await assert.rejects(
    readClip(directory, position, undefined, async () => new Response(null, { status: 404 })),
    /could not be fetched/,
  );
  await assert.rejects(
    readClip(directory, position, undefined, async () => new Response(new Uint8Array([0, 1]))),
    /incomplete/,
  );
});
