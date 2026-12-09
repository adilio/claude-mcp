# sample-app (SYNTHETIC)

A tiny made-up app with security problems planted on purpose, so wizcli and
Claude Code have something to find and fix. Not a real product; never deploy it.
The `PAYMENTS_API_KEY` value is fake and inert.

| Path | What | Planted finding |
| --- | --- | --- |
| `services/api` | Node HTTP API, Dockerfile, `k8s/` LoadBalancer Service | lodash 4.17.20 (CVE-2021-23337 and others) |
| `services/api/src/server.js` | `/ping` passes the `host` query parameter to `child_process.exec` | Command injection (SAST) |
| `services/api/src/config.js` | Hard-coded `PAYMENTS_API_KEY` | Fake secret |
| `services/batch` | Node report job | lodash 4.17.20 again (a second, separate finding) |
| `infra/main.tf` | Public S3 bucket; security group open to `0.0.0.0/0` on 22 and 80 | IaC misconfiguration |

Run a service's tests with `npm ci && npm test` in its folder (needs Node.js 20+).

Undo any changes made during the workshop: `git checkout -- sample-app` from the repo root.
