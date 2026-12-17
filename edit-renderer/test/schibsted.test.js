import test from 'node:test';
import assert from 'node:assert/strict';
import { checkSafeZones, FORMATS, SCHIBSTED_CPC } from '../src/safezones.js';

test('Takeover använder Schibsteds exakta säkerhetsyta', () => {
  assert.deepEqual(FORMATS['schibsted-takeover'], {
    W: 640, H: 1000, safe: { top: 42, bottom: 205, left: 52, right: 52 },
  });
  assert.deepEqual(checkSafeZones([{ id: 'inuti', x: 52, y: 42, w: 536, h: 753 }], 'schibsted-takeover', { tolerance: 0 }), []);
  for (const box of [
    { id: 'vänster', x: 51, y: 42, w: 10, h: 10 },
    { id: 'höger', x: 587, y: 42, w: 2, h: 10 },
    { id: 'topp', x: 52, y: 41, w: 10, h: 10 },
    { id: 'botten', x: 52, y: 794, w: 10, h: 2 },
  ]) assert.equal(checkSafeZones([box], 'schibsted-takeover', { tolerance: 0 }).length, 1);
});

test('CPC har tre format och ingen påhittad säkerhetsyta', () => {
  assert.deepEqual(SCHIBSTED_CPC.sizes, [{ W: 320, H: 320 }, { W: 640, H: 320 }, { W: 250, H: 600 }]);
  assert.equal(SCHIBSTED_CPC.safeArea, null);
});
