import { readBody, issue, verify, secret } from '../../lib/auth.js';
import crypto from 'node:crypto';
const esc = (s='') => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function page(res, q, error='') {
  const fields = ['client_id','redirect_uri','state','code_challenge','code_challenge_method','scope','response_type','resource']
    .map(k => `<input type="hidden" name="${k}" value="${esc(q[k]||'')}">`).join('');
  res.writeHead(error ? 401 : 200, {'Content-Type':'text/html'});
  res.end(`<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ashen MCP — Authorize</title>
<style>body{font-family:system-ui;background:#0b0e14;color:#e6e6e6;display:grid;place-items:center;min-height:100vh;margin:0}.card{background:#151a24;padding:2rem;border-radius:16px;max-width:380px;width:90%}input[type=password]{width:100%;padding:.7rem;border-radius:8px;border:1px solid #333;background:#0b0e14;color:#fff;box-sizing:border-box}button{width:100%;padding:.8rem;margin-top:1rem;border:0;border-radius:8px;background:#f59e0b;font-weight:700;cursor:pointer}.err{color:#f87171}</style></head>
<body><form class="card" method="POST"><h2>🏛️ Ashen MCP</h2><p>Enter your Ashen MCP access token to authorize this client to trigger renders.</p>
${error?`<p class="err">${esc(error)}</p>`:''}${fields}
<input type="password" name="token" placeholder="MCP access token" autocomplete="current-password" required>
<button type="submit">Authorize</button></form></body></html>`);
}
export default async function handler(req, res) {
  const url = new URL(req.url, 'https://x');
  if (req.method === 'GET') return page(res, Object.fromEntries(url.searchParams));
  if (req.method !== 'POST') { res.writeHead(405); return res.end(); }
  const q = await readBody(req);
  const client = verify(q.client_id, 'client');
  // Also accept ChatGPT CIMD client_id (https URL) — redirect must be chatgpt.com
  const cimd = typeof q.client_id === 'string' && q.client_id.startsWith('https://');
  const redirectOk = client ? client.redirect_uris.includes(q.redirect_uri)
    : cimd && /^https:\/\/chatgpt\.com\//.test(q.redirect_uri || '');
  if (!redirectOk) { res.writeHead(400, {'Content-Type':'text/plain'}); return res.end('invalid client_id or redirect_uri'); }
  if (q.code_challenge_method && q.code_challenge_method !== 'S256') { res.writeHead(400); return res.end('code_challenge_method must be S256'); }
  const token = q.token || '';
  if (!secret() || token.length !== secret().length || !crypto.timingSafeEqual(Buffer.from(token), Buffer.from(secret()))) {
    return page(res, q, 'Wrong token. Try again.');
  }
  const code = issue({ typ: 'code', client_id: q.client_id, redirect_uri: q.redirect_uri, code_challenge: q.code_challenge || '', scope: q.scope || 'ashen:render' }, 300);
  const dest = new URL(q.redirect_uri);
  dest.searchParams.set('code', code);
  if (q.state) dest.searchParams.set('state', q.state);
  res.writeHead(302, { Location: dest.toString() }); res.end();
}
