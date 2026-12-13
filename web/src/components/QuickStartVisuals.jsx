import { mcpURL } from '../data/siteData';

// Light app windows over the landscape art, in the same style as the Benefits cards.
function Window({ title, children }) {
  return (
    <div className="qs-window">
      <div className="qs-window-bar">
        <span className="qs-dots" aria-hidden="true"><i /><i /><i /></span>
        <span className="qs-window-title">{title}</span>
      </div>
      <div className="qs-window-body">{children}</div>
    </div>
  );
}

export function ConnectVisual() {
  return (
    <Window title="Terminal">
      <p className="qs-line"><span className="qs-prompt">$</span> claude mcp add --transport http oz {mcpURL}</p>
      <p className="qs-line qs-ok">Added HTTP MCP server oz with URL: {mcpURL}</p>
      <p className="qs-line"><span className="qs-prompt">$</span> claude mcp list</p>
      <p className="qs-line">oz: {mcpURL} (HTTP) <span className="qs-ok">✓ Connected</span></p>
    </Window>
  );
}

export function ClientsVisual() {
  return (
    <Window title="mcp.json">
      <div className="qs-tabs" aria-hidden="true">
        <span className="is-active">Cursor</span>
        <span>VS Code</span>
        <span>Codex</span>
        <span>Windsurf</span>
      </div>
      <pre className="qs-code">{`{
  "mcpServers": {
    "oz": {
      "url": "${mcpURL}"
    }
  }
}`}</pre>
      <p className="qs-note">No API key. Every client points at the same URL.</p>
    </Window>
  );
}

export function AskVisual() {
  return (
    <Window title="Claude Code">
      <p className="qs-chat qs-user">How do I run code after the response is sent? We use FastAPI 0.115.</p>
      <div className="qs-tool">
        <span className="qs-tool-name">oz · search_docs</span>
        <code>query="run code after response", library="fastapi", version="0.115.0"</code>
      </div>
      <div className="qs-result">
        <strong>Background Tasks</strong>
        <span>docs/en/docs/tutorial/background-tasks.md · fastapi@0.115.0</span>
      </div>
      <p className="qs-chat">Use <code>BackgroundTasks</code>: add it as a parameter, then call <code>add_task()</code>…</p>
    </Window>
  );
}
