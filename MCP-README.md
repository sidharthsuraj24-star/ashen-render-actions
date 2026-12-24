# Ashen MCP Server

Remote MCP server (Streamable HTTP, stateless) exposing Ashen Engine renders to ChatGPT / any MCP client.
Endpoint: `/mcp` on the Vercel deployment. Tools: `list_scenes`, `render_scene`, `get_render_status`, `get_render_image`.
Renders run on the existing GitHub Actions workflow `.github/workflows/ashen-render.yml` (unchanged).

## Auth
OAuth 2.1 authorization-code + PKCE S256, dynamic client registration, refresh tokens.
Authorize page asks for the `MCP_AUTH_TOKEN` value (also accepted directly as a Bearer token by non-OAuth clients).
Discovery: `/.well-known/oauth-protected-resource`, `/.well-known/oauth-authorization-server`.

## Required Vercel env vars (Production)
- `MCP_AUTH_TOKEN` — long random secret you choose; this is what you type on the authorize page.
- `GITHUB_TOKEN` — GitHub fine-grained PAT, repository access: only `ashen-render-actions`,
  permissions: Actions = Read and write, Contents = Read-only, Metadata = Read-only.
Never commit either value to this repo.

## Connect in ChatGPT (web)
chatgpt.com/plugins → + → Add custom MCP server → Server URL = `https://<deployment>/mcp`,
Authentication = OAuth → Create → sign in with your MCP_AUTH_TOKEN on the authorize page.
