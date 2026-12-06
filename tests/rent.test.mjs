import test from 'node:test';
import assert from 'node:assert/strict';
import {change, officialURL} from '../web/rent.mjs';

test('rental changes preserve missing endpoints, declines and zero change', () => {
  const values = {a:120, b:90};
  assert.equal(change(values, 'a', 'b'), -.25);
  assert.equal(change(values, 'a', 'a'), 0);
  assert.equal(change(values, 'a', 'c'), null);
  assert.equal(change(values, 'c', 'b'), null);
});

test('official links identify the selected geography, measure and months', () => {
  const url = new URL(officialURL('27.80', '2019-04', '2024-06'));
  assert.equal(url.searchParams.get('selectedNodeIds'), '1D27,2D80');
  assert.equal(url.searchParams.get('refPeriods'), '20190401,20240601');
});
