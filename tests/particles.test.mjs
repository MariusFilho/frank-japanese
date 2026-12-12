import assert from 'node:assert/strict';
import test from 'node:test';
import { particleBreakdown } from '../static/particles.mjs';

test('splits the particles a noun token carries', () => {
  assert.deepEqual(particleBreakdown('菖蒲と', '菖蒲', 'en'), [{ particle: 'と', meaning: 'and, with; quotes' }]);
  assert.deepEqual(particleBreakdown('山には', '山', 'pt').map(p => p.particle), ['に', 'は']);
  assert.deepEqual(particleBreakdown('村からも', '村', 'en').map(p => p.particle), ['から', 'も']);
});

test('leaves verbs, adjectives and unknown endings alone', () => {
  assert.deepEqual(particleBreakdown('行くと', '行く', 'en'), []);
  assert.deepEqual(particleBreakdown('大きいの', '大きい', 'en'), []);
  assert.deepEqual(particleBreakdown('おじいさんだ', 'おじいさん', 'en'), []);
  assert.deepEqual(particleBreakdown('桃', '桃', 'en'), []);
});
