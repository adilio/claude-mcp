// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const http = require('node:http');
const { exec } = require('node:child_process');
const { renderGreeting } = require('./greeting');
const config = require('./config');

function handle(req, res) {
  const url = new URL(req.url, 'http://localhost');

  if (url.pathname === '/greet') {
    res.setHeader('content-type', 'text/plain');
    res.end(renderGreeting(url.searchParams.get('name') || 'world'));
    return;
  }

  if (url.pathname === '/ping') {
    const host = url.searchParams.get('host');
    exec('ping -c 1 ' + host, (err, stdout) => {
      res.statusCode = err ? 502 : 200;
      res.end(err ? 'unreachable' : stdout);
    });
    return;
  }

  res.statusCode = 404;
  res.end('not found');
}

if (require.main === module) {
  http.createServer(handle).listen(config.port);
}

module.exports = { handle };
