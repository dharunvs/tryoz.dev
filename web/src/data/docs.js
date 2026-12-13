export const TRYOZ_BASE_URL = 'https://tryoz.dev/';
export const TRYOZ_MCP_URL = `${TRYOZ_BASE_URL}mcp/`;
export const TRYOZ_GITHUB_URL = 'https://github.com/dharunvs/tryoz.dev';

export const DOC_DEFAULT_SECTION = 'overview';

export const DOC_SECTION_GROUPS = [
  {
    title: 'Get Started',
    items: [
      { id: 'overview', label: 'Introduction' },
      { id: 'quickstart', label: 'Quickstart' },
    ],
  },
  {
    title: 'Use Oz',
    items: [
      { id: 'mcp', label: 'MCP' },
      { id: 'api', label: 'REST API' },
    ],
  },
  {
    title: 'How it works',
    items: [
      { id: 'retrieval', label: 'Retrieval' },
      { id: 'ingest', label: 'Ingest' },
      { id: 'evaluation', label: 'Evaluation' },
    ],
  },
];

export const DOC_SECTIONS = DOC_SECTION_GROUPS.flatMap((group) => group.items);

export const DOC_PAGE_TOC = {
  overview: [
    { id: 'core-concepts', label: 'Core concepts' },
    { id: 'agent-rules', label: 'Agent rules' },
  ],
  quickstart: [
    { id: 'connect-agent', label: 'Connect an agent' },
    { id: 'ask-question', label: 'Ask a question' },
    { id: 'self-host', label: 'Run your own' },
  ],
  mcp: [
    { id: 'tools', label: 'Tools' },
    { id: 'client-configurations', label: 'Client configurations' },
    { id: 'stdio', label: 'Local stdio' },
  ],
  api: [
    { id: 'libraries', label: 'GET /libraries' },
    { id: 'search', label: 'GET /search' },
    { id: 'errors', label: 'Errors' },
  ],
  retrieval: [
    { id: 'pipeline', label: 'Pipeline' },
    { id: 'versions', label: 'Version resolution' },
    { id: 'good-queries', label: 'Good queries' },
  ],
  ingest: [
    { id: 'run-flow', label: 'Run flow' },
    { id: 'safeguards', label: 'Safeguards' },
    { id: 'add-a-version', label: 'Add a version' },
  ],
  evaluation: [
    { id: 'dataset', label: 'Dataset' },
    { id: 'results', label: 'Results' },
    { id: 'reproduce', label: 'Reproduce' },
  ],
};

export function buildMCPClients(endpoint = TRYOZ_MCP_URL) {
  return [
    {
      name: 'Claude Code',
      configPath: 'one command',
      setup: `claude mcp add --transport http oz ${endpoint}`,
    },
    {
      name: 'Cursor / Windsurf',
      configPath: '~/.cursor/mcp.json',
      setup: `{
  "mcpServers": {
    "oz": { "url": "${endpoint}" }
  }
}`,
    },
    {
      name: 'Codex',
      configPath: '~/.codex/config.toml',
      setup: `[mcp_servers.oz]
url = "${endpoint}"`,
    },
    {
      name: 'VS Code',
      configPath: '.vscode/mcp.json',
      setup: `{
  "servers": {
    "oz": { "type": "http", "url": "${endpoint}" }
  }
}`,
    },
  ];
}

export function getDocSection(sectionId) {
  return DOC_SECTIONS.find((section) => section.id === sectionId) ?? DOC_SECTIONS[0];
}

export function getDocGroup(sectionId) {
  return DOC_SECTION_GROUPS.find((group) => group.items.some((section) => section.id === sectionId));
}
