// SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
'use strict';

const PAYMENTS_API_KEY = 'wizfake_SYNTHETIC_canary_9d41c7e2b0';

module.exports = {
  port: Number(process.env.PORT || 8080),
  paymentsApiKey: PAYMENTS_API_KEY,
};
