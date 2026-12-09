// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const test = require('node:test');
const assert = require('node:assert');
const { handle } = require('../src/server');

function call(path) {
  return new Promise((resolve) => {
    const res = {
      statusCode: 200,
      setHeader() {},
      end(body) { resolve({ status: this.statusCode, body: String(body) }); },
    };
    handle({ url: path }, res);
  });
}

test('GET /greet', async () => {
  const r = await call('/greet?name=Ada');
  assert.strictEqual(r.status, 200);
  assert.strictEqual(r.body, 'Hello, Ada!');
});

test('unknown path is 404', async () => {
  const r = await call('/nope');
  assert.strictEqual(r.status, 404);
});
