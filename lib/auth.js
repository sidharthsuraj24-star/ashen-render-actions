import crypto from 'node:crypto';
export const secret = () => process.env.MCP_AUTH_TOKEN || '';
const b64 = (x) => Buffer.from(x).toString('base64url');
const unb64 = (x) => Buffer.from(x, 'base64url').toString();
const sign = (data) => crypto.createHmac('sha256', secret()).update(data).digest('base64url');
export function issue(payload, ttlSec) {
  const body = b64(JSON.stringify({ ...payload, exp: Math.floor(Date.now()/1000) + ttlSec, iat: Math.floor(Date.now()/1000) }));
  return `${body}.${sign(body)}`;
}
export function verify(token, typ) {
  if (!secret() || !token || !token.includes('.')) return null;
  const [body, sig] = token.split('.');
  const expected = sign(body);
  if (sig.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) return null;
  try { const p = JSON.parse(unb64(body)); if (p.exp < Date.now()/1000 || (typ && p.typ !== typ)) return null; return p; } catch { return null; }
}
export function isAuthorized(req) {
  if (!secret()) return false;
  const h = req.headers.authorization || '';
  const token = h.startsWith('Bearer ') ? h.slice(7) : '';
  if (!token) return false;
  if (token.length === secret().length && crypto.timingSafeEqual(Buffer.from(token), Buffer.from(secret()))) return true;
  return !!verify(token, 'access');
}
export const baseUrl = (req) => process.env.PUBLIC_BASE_URL || `https://${req.headers['x-forwarded-host'] || req.headers.host}`;
export function unauthorized(req, res) {
  res.writeHead(401, { 'Content-Type': 'application/json', 'WWW-Authenticate': `Bearer resource_metadata="${baseUrl(req)}/.well-known/oauth-protected-resource"` });
  res.end(JSON.stringify({ error: 'unauthorized', error_description: 'OAuth access token required' }));
}
export async function readBody(req) {
  const chunks = []; for await (const c of req) chunks.push(c);
  const raw = Buffer.concat(chunks).toString();
  if (!raw) return {};
  if ((req.headers['content-type'] || '').includes('application/x-www-form-urlencoded')) return Object.fromEntries(new URLSearchParams(raw));
  try { return JSON.parse(raw); } catch { return {}; }
}
export const json = (res, status, obj, headers={}) => { res.writeHead(status, {'Content-Type':'application/json', ...headers}); res.end(JSON.stringify(obj)); };
