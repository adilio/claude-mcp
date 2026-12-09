// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const test = require('node:test');
const assert = require('node:assert');
const { buildReport } = require('../src/report');

test('sums counts per day, sorted', () => {
  const rows = [
    { day: '2026-01-02', count: 2 },
    { day: '2026-01-01', count: 1 },
    { day: '2026-01-02', count: 3 },
  ];
  assert.strictEqual(buildReport('ops', rows), 'Report for ops\n2026-01-01: 1\n2026-01-02: 5');
});

test('escapes the team name', () => {
  assert.strictEqual(buildReport('<ops>', []), 'Report for &lt;ops&gt;');
});
