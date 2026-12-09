// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const fs = require('node:fs');
const { buildReport } = require('./report');

const [team, file] = process.argv.slice(2);
if (!team || !file) {
  console.error('usage: node src/run.js TEAM ROWS.json');
  process.exit(2);
}
console.log(buildReport(team, JSON.parse(fs.readFileSync(file, 'utf8'))));
