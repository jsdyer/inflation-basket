import assert from 'node:assert/strict';
import test from 'node:test';
import {compare, period, signed} from '../web/mexico/model.mjs';

test('both indexes start at 100 and differences use unrounded cumulative change', () => {
  const rows = [['2026-09', 165, 146.075], ['2026-10', 160.1, 147.026], ['2026-11', 169.3, 148.176]];
  const result = compare(rows, '2026-10', '2026-11');
  assert.deepEqual(result.values[0].slice(3), [100, 100]);
  assert.equal(signed(result.mexico), '+0.78');
  assert.equal(signed(result.canada), '+5.75');
  assert.equal(signed(result.gap), '-4.96');
  assert.equal(result.values.length, 2);
  assert.throws(() => compare(rows, '2026-10', '2026-09'));
  assert.throws(() => compare(rows, '2026-08', '2026-09'));
  assert.throws(() => compare([['2026-09', 0, 140], rows[1]], '2026-09', '2026-10'));
});

test('share dates must be exact shared months, otherwise use a full recent year', () => {
  const months = ['2025-11','2025-12', ...Array.from({length:11}, (_, i) => '2026-' + String(i+1).padStart(2,'0'))];
  const choose = text => period(months, new URLSearchParams(text));
  assert.deepEqual(choose(''), {from:'2025-11', to:'2026-11', fallback:false});
  assert.deepEqual(choose('from=2025-12&to=2026-08'), {from:'2025-12', to:'2026-08'});
  assert.equal(choose('from=2026-01&to=2026-01').fallback, true);
  assert.equal(choose('from=2025-12&to=2029-01').fallback, true);
});
