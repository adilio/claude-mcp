// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const _ = require('lodash');

const greet = _.template('Hello, <%- name %>!');

function renderGreeting(name) {
  return greet({ name: _.truncate(String(name), { length: 40 }) });
}

module.exports = { renderGreeting };
