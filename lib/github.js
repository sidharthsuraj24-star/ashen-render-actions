import zlib from 'node:zlib';
const OWNER = process.env.GITHUB_OWNER || 'sidharthsuraj24-star';
const REPO = process.env.GITHUB_REPO || 'ashen-render-actions';
const WORKFLOW = process.env.GITHUB_WORKFLOW || 'ashen-render.yml';
const API = `https://api.github.com/repos/${OWNER}/${REPO}`;
async function gh(path, opts = {}) {
  if (!process.env.GITHUB_TOKEN) throw new Error('Server not configured: GITHUB_TOKEN env var missing. Ask the owner to add a fine-grained PAT (Actions: read/write, Contents: read, this repo only) in Vercel env vars.');
  const r = await fetch(`${API}${path}`, { ...opts, headers: { Authorization: `Bearer ${process.env.GITHUB_TOKEN}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'Content-Type': 'application/json', ...(opts.headers||{}) } });
  if (opts.raw) { if (!r.ok) throw new Error(`GitHub ${r.status}: ${(await r.text()).slice(0,300)}`); return r; }
  const text = await r.text(); let data; try { data = text ? JSON.parse(text) : {}; } catch { data = { raw: text }; }
  if (!r.ok) throw new Error(`GitHub ${r.status}: ${data.message || text.slice(0,300)}`);
  return data;
}
export async function dispatchRender(scene) {
  const before = await gh(`/actions/workflows/${WORKFLOW}/runs?per_page=1`);
  const prevId = before.workflow_runs?.[0]?.id || 0;
  await gh(`/actions/workflows/${WORKFLOW}/dispatches`, { method: 'POST', body: JSON.stringify({ ref: 'main', inputs: { scene } }) });
  for (let i = 0; i < 10; i++) {
    await new Promise(r => setTimeout(r, 2000));
    const runs = await gh(`/actions/workflows/${WORKFLOW}/runs?per_page=5&event=workflow_dispatch`);
    const run = runs.workflow_runs?.find(x => x.id > prevId);
    if (run) return runSummary(run);
  }
  return { status: 'dispatched', note: 'Render dispatched; run not yet visible. Call get_render_status with no run_id shortly.' };
}
export const runSummary = (r) => ({ run_id: r.id, run_number: r.run_number, status: r.status, conclusion: r.conclusion, scene_url: r.html_url, created_at: r.created_at, updated_at: r.updated_at });
export async function getStatus(runId) {
  if (runId) return runSummary(await gh(`/actions/runs/${runId}`));
  const runs = await gh(`/actions/workflows/${WORKFLOW}/runs?per_page=5`);
  return { runs: (runs.workflow_runs || []).map(runSummary) };
}
function unzipFirstPng(buf) {
  // Parse central directory; artifact zip contains ashen-render.png (stored or deflated)
  let eocd = -1;
  for (let i = buf.length - 22; i >= 0; i--) { if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break; } }
  if (eocd < 0) throw new Error('Artifact is not a valid zip');
  const count = buf.readUInt16LE(eocd + 10); let off = buf.readUInt32LE(eocd + 16);
  for (let n = 0; n < count; n++) {
    if (buf.readUInt32LE(off) !== 0x02014b50) break;
    const method = buf.readUInt16LE(off + 10), compSize = buf.readUInt32LE(off + 20);
    const nameLen = buf.readUInt16LE(off + 28), extraLen = buf.readUInt16LE(off + 30), commentLen = buf.readUInt16LE(off + 32);
    const localOff = buf.readUInt32LE(off + 42);
    const name = buf.subarray(off + 46, off + 46 + nameLen).toString();
    if (name.toLowerCase().endsWith('.png')) {
      const lNameLen = buf.readUInt16LE(localOff + 26), lExtraLen = buf.readUInt16LE(localOff + 28);
      const dataStart = localOff + 30 + lNameLen + lExtraLen;
      const comp = buf.subarray(dataStart, dataStart + compSize);
      return method === 0 ? Buffer.from(comp) : zlib.inflateRawSync(comp);
    }
    off += 46 + nameLen + extraLen + commentLen;
  }
  throw new Error('No PNG found in artifact');
}
export async function getImage(runId) {
  let run;
  if (runId) run = await gh(`/actions/runs/${runId}`);
  else { const runs = await gh(`/actions/workflows/${WORKFLOW}/runs?per_page=10&status=success`); run = runs.workflow_runs?.[0]; if (!run) throw new Error('No successful render run found yet'); }
  if (run.status !== 'completed' || run.conclusion !== 'success') throw new Error(`Run ${run.id} is ${run.status}/${run.conclusion || 'pending'} — not ready. Poll get_render_status.`);
  const arts = await gh(`/actions/runs/${run.id}/artifacts`);
  const art = arts.artifacts?.find(a => !a.expired);
  if (!art) throw new Error('No artifact on this run (may have expired)');
  const r = await gh(`/actions/artifacts/${art.id}/zip`, { raw: true });
  const zip = Buffer.from(await r.arrayBuffer());
  const png = unzipFirstPng(zip);
  return { run_id: run.id, artifact: art.name, png_base64: png.toString('base64'), bytes: png.length };
}
