import { readBody, json, issue, secret } from '../../lib/auth.js';
export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'method_not_allowed' });
  if (!secret()) return json(res, 503, { error: 'server_not_configured' });
  const body = await readBody(req);
  const redirect_uris = Array.isArray(body.redirect_uris) ? body.redirect_uris.filter(u => typeof u === 'string' && u.startsWith('https://')) : [];
  if (!redirect_uris.length) return json(res, 400, { error: 'invalid_redirect_uri' });
  const client_id = issue({ typ: 'client', redirect_uris, name: body.client_name || 'mcp-client' }, 365 * 24 * 3600);
  return json(res, 201, { client_id, client_id_issued_at: Math.floor(Date.now()/1000), redirect_uris, grant_types: ['authorization_code', 'refresh_token'], response_types: ['code'], token_endpoint_auth_method: 'none', client_name: body.client_name || 'mcp-client' });
}
