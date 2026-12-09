// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const _ = require('lodash');

const header = _.template('Report for <%- team %>');

function buildReport(team, rows) {
  const byDay = _.groupBy(rows, 'day');
  const lines = _.sortBy(Object.keys(byDay)).map((day) => day + ': ' + _.sumBy(byDay[day], 'count'));
  return [header({ team })].concat(lines).join('\n');
}

module.exports = { buildReport };
