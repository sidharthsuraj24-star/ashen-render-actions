import { isAuthorized, unauthorized, readBody, json, secret } from '../lib/auth.js';
import { dispatchRender, getStatus, getImage } from '../lib/github.js';

const SCENES = ['colonnade', 'courtyard', 'mobile', 'meridian'];
const TOOLS = [
  { name: 'list_scenes', description: 'List Ashen Engine scenes available to render.', inputSchema: { type: 'object', properties: {}, additionalProperties: false } },
  { name: 'render_scene', description: 'Trigger an Ashen Engine render on GitHub Actions (1280x720 PNG). Returns the run_id; poll get_render_status, then get_render_image.', inputSchema: { type: 'object', properties: { scene: { type: 'string', enum: SCENES, default: 'colonnade', description: 'Scene to render' } }, additionalProperties: false } },
  { name: 'get_render_status', description: 'Check progress of a render run by run_id, or list recent runs if omitted.', inputSchema: { type: 'object', properties: { run_id: { type: 'integer', description: 'GitHub Actions run id from render_scene' } }, additionalProperties: false } },
  { name: 'get_render_image', description: 'Retrieve the rendered PNG image for a completed successful run (latest successful if run_id omitted).', inputSchema: { type: 'object', properties: { run_id: { type: 'integer' } }, additionalProperties: false } },
];
const text = (obj) => ({ content: [{ type: 'text', text: typeof obj === 'string' ? obj : JSON.stringify(obj, null, 2) }] });

async function callTool(name, args = {}) {
  if (name === 'list_scenes') return text({ scenes: SCENES, resolution: '1280x720', engine: 'Ashen Core 0.1.0rc6' });
  if (name === 'render_scene') {
    const scene = args.scene || 'colonnade';
    if (!SCENES.includes(scene)) throw new Error(`Unknown scene "${scene}". Valid: ${SCENES.join(', ')}`);
    return text(await dispatchRender(scene));
  }
  if (name === 'get_render_status') return text(await getStatus(args.run_id));
  if (name === 'get_render_image') {
    const img = await getImage(args.run_id);
    return { content: [
      { type: 'text', text: `Rendered image from run ${img.run_id} (artifact ${img.artifact}, ${img.bytes} bytes)` },
      { type: 'image', data: img.png_base64, mimeType: 'image/png' },
    ]};
  }
  throw new Error(`Unknown tool: ${name}`);
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Authorization, Content-Type, Mcp-Session-Id, MCP-Protocol-Version');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS');
  if (req.method === 'OPTIONS') { res.writeHead(204); return res.end(); }
  if (!secret()) return json(res, 503, { error: 'server_not_configured', error_description: 'MCP_AUTH_TOKEN env var not set on Vercel' });
  if (!isAuthorized(req)) return unauthorized(req, res);
  if (req.method === 'GET') return json(res, 405, { error: 'method_not_allowed', error_description: 'Stateless Streamable HTTP: POST JSON-RPC to /mcp' });
  if (req.method !== 'POST') return json(res, 405, { error: 'method_not_allowed' });
  const msg = await readBody(req);
  const reply = (result) => json(res, 200, { jsonrpc: '2.0', id: msg.id ?? null, result });
  const fail = (code, message) => json(res, 200, { jsonrpc: '2.0', id: msg.id ?? null, error: { code, message } });
  try {
    switch (msg.method) {
      case 'initialize':
        return reply({ protocolVersion: msg.params?.protocolVersion || '2025-03-26', capabilities: { tools: {} }, serverInfo: { name: 'ashen-mcp', version: '1.0.0' }, instructions: 'Render Ashen Engine scenes: render_scene -> get_render_status -> get_render_image.' });
      case 'notifications/initialized':
      case 'notifications/cancelled':
        res.writeHead(202); return res.end();
      case 'ping': return reply({});
      case 'tools/list': return reply({ tools: TOOLS });
      case 'tools/call': {
        try { return reply(await callTool(msg.params?.name, msg.params?.arguments || {})); }
        catch (e) { return reply({ content: [{ type: 'text', text: `Error: ${e.message}` }], isError: true }); }
      }
      default: return fail(-32601, `Method not found: ${msg.method}`);
    }
  } catch (e) { return fail(-32603, e.message); }
}
