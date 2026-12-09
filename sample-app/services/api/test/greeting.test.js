// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const test = require('node:test');
const assert = require('node:assert');
const { renderGreeting } = require('../src/greeting');

test('greets by name', () => {
  assert.strictEqual(renderGreeting('Ada'), 'Hello, Ada!');
});

test('escapes HTML in the name', () => {
  assert.strictEqual(renderGreeting('<b>'), 'Hello, &lt;b&gt;!');
});

test('truncates long names', () => {
  assert.ok(renderGreeting('x'.repeat(100)).length < 60);
});
