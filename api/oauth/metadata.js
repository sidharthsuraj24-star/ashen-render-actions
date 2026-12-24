import { baseUrl, json } from '../../lib/auth.js';
export default function handler(req, res) {
  const b = baseUrl(req);
  if (req.url.includes('oauth-protected-resource')) {
    return json(res, 200, { resource: `${b}/mcp`, authorization_servers: [b], scopes_supported: ['ashen:render'], bearer_methods_supported: ['header'] });
  }
  return json(res, 200, {
    issuer: b,
    authorization_endpoint: `${b}/oauth/authorize`,
    token_endpoint: `${b}/oauth/token`,
    registration_endpoint: `${b}/oauth/register`,
    response_types_supported: ['code'],
    grant_types_supported: ['authorization_code', 'refresh_token'],
    code_challenge_methods_supported: ['S256'],
    token_endpoint_auth_methods_supported: ['none'],
    scopes_supported: ['ashen:render', 'offline_access'],
  });
}
