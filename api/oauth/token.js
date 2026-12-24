import { readBody, json, issue, verify } from '../../lib/auth.js';
import crypto from 'node:crypto';
const tokens = (scope) => ({
  access_token: issue({ typ: 'access', scope: scope || 'ashen:render' }, 3600),
  token_type: 'Bearer', expires_in: 3600,
  refresh_token: issue({ typ: 'refresh', scope: scope || 'ashen:render' }, 30 * 24 * 3600),
  scope: scope || 'ashen:render',
});
export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'method_not_allowed' });
  const q = await readBody(req);
  if (q.grant_type === 'refresh_token') {
    const p = verify(q.refresh_token, 'refresh');
    if (!p) return json(res, 400, { error: 'invalid_grant' });
    return json(res, 200, tokens(p.scope));
  }
  if (q.grant_type !== 'authorization_code') return json(res, 400, { error: 'unsupported_grant_type' });
  const p = verify(q.code, 'code');
  if (!p) return json(res, 400, { error: 'invalid_grant', error_description: 'code expired or invalid' });
  if (q.redirect_uri && q.redirect_uri !== p.redirect_uri) return json(res, 400, { error: 'invalid_grant', error_description: 'redirect_uri mismatch' });
  if (p.code_challenge) {
    const hash = crypto.createHash('sha256').update(q.code_verifier || '').digest('base64url');
    if (hash !== p.code_challenge) return json(res, 400, { error: 'invalid_grant', error_description: 'PKCE verification failed' });
  }
  return json(res, 200, tokens(p.scope));
}
