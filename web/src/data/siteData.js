export const docsURL = '/docs';
export const playgroundURL = '/playground';
export const githubURL = 'https://github.com/dharunvs/tryoz.dev';
export const mcpURL = 'https://tryoz.dev/mcp/';

export const navLinks = [
  { label: 'Quick Start', href: '/#features' },
  { label: 'Benefits', href: '/#benefits' },
  { label: 'Benchmarks', href: '/#benchmarks' },
  { label: 'GitHub', href: githubURL },
  { label: 'Docs', href: docsURL },
  { label: 'Contact', href: '/contact' },
];

export const footerGroups = [
  {
    title: 'Product',
    links: [
      { label: 'Quick Start', href: '/#features' },
      { label: 'Benefits', href: '/#benefits' },
          { label: 'How it works', href: '/#how-it-works' },
    ],
  },
  {
    title: 'Company',
    links: [
      { label: 'Docs', href: docsURL },
          { label: 'Contact', href: '/contact' },
    ],
  },
  {
    title: 'Legal',
    links: [
      { label: 'Terms of Service', href: '/terms-of-service' },
      { label: 'Privacy Policy', href: '/privacy-policy' },
    ],
  },
];

export const featureSteps = [
  {
    key: 'connect',
    label: 'CONNECT',
    title: 'Add Oz to your agent',
    description: 'One command registers the Oz MCP server with Claude Code.',
    command: `claude mcp add --transport http oz ${mcpURL}`,
    postDescription: 'No account and no API key. The server is free and open source.',
    visual: 'connect',
    bg: '/images/b15fb12b-0345-4945-80fc-2208e9ca24b3.webp',
  },
  {
    key: 'clients',
    label: 'AGENT',
    title: 'Use any MCP client',
    description:
      'Cursor, VS Code, Codex, Windsurf and other MCP clients connect to the same URL. Copy-paste configs for each are in the docs.',
    visual: 'clients',
    bg: '/images/b5a98f5a-da1e-4faf-ac12-cbad00235545.webp',
  },
  {
    key: 'ask',
    label: 'ASK',
    title: 'Ask about the version you use',
    description:
      'Your agent calls <code>search_docs</code> with the library and version from your project, and answers from passages that link back to the exact source file.',
    visual: 'ask',
    bg: '/images/5def170d-b401-4b3f-abd7-bf137a39928c.webp',
  },
];

export const benefits = [
  {
    title: 'Reduce token usage',
    description:
      'Oz gives your agent the exact docs it needs, so it spends fewer tokens searching, guessing, or reading unrelated context.',
    bg: '/images/5def170d-b401-4b3f-abd7-bf137a39928c.webp'
  },
  {
    title: 'Reduce hallucinations',
    description:
      'Your agent works from indexed documentation instead of memory, helping it avoid fake APIs, outdated methods, and wrong examples.',
    bg: '/images/360a8ec7-37bc-46e0-a9e3-15ae0ac93423.webp'
  },
  {
    title: 'Version-aware docs',
    description:
      'Oz understands library versions, so your agent can use the docs that match your project instead of mixing old and new APIs.',
    bg: '/images/b5a98f5a-da1e-4faf-ac12-cbad00235545.webp'
  },
];

export const howSteps = [
  {
    number: '01',
    title: 'Connect Oz',
    description: 'Add the Oz MCP server to Claude Code, Cursor, Codex or VS Code with one command or a short config entry.',
  },
  {
    number: '02',
    title: 'Agent fetches docs',
    description: 'When your agent needs an API, it calls search_docs with the library and version from your lockfile. Oz returns the best passages, reranked.',
  },
  {
    number: '03',
    title: 'Write accurate code',
    description: 'Your agent writes code against the docs for the version you actually use, with a link to every passage it relied on.',
  },
];

export const useCases = [
  {
    key: 'index-docs',
    label: 'INDEX',
    title: 'Index docs',
    description: 'Each library version is cloned from its Git repository at a pinned tag and commit, then split into searchable passages.',
  },
  {
    key: 'live-indexing',
    label: 'TRACK',
    title: 'Watch every sync',
    description: 'Every index run is logged with its commit, page count and chunk count, so you can see exactly what an agent is reading.',
  },
  {
    key: 'ask-docs',
    label: 'QUERY',
    title: 'Ask a library at a version',
    description: 'Pick the library and version, get the passages that answer the question, each with its source path.',
  },
  {
    key: 'mcp-endpoint',
    label: 'CONNECT',
    title: 'One endpoint for every agent',
    description: 'The same index is served over MCP to Claude Code, Cursor, Codex and any other MCP client.',
  },
];

export const faqs = [
  {
    question: "What is Oz?",
    answer: "Oz helps AI coding agents connect to updated documentation through Oz MCP, so they can use real library context while writing code.",
  },
  {
    question: "Which coding agents does Oz work with?",
    answer: "Oz is built for MCP-ready tools like Claude, Cursor, Codex, VS Code, and other AI coding agents.",
  },
  {
    question: "How do I install Oz?",
    answer: "Run npx tryoz setup and pick your agent, or add the server directly: claude mcp add --transport http oz https://tryoz.dev/mcp/ (Cursor, Codex and VS Code configs are in the docs).",
  },
  {
    question: "Why does my agent need updated docs?",
    answer: "LLMs can rely on old training data. Oz gives them access to current docs, helping reduce outdated APIs and wrong code suggestions.",
  },
  {
    question: "Do I need to change my current workflow?",
    answer: "No. Oz connects to the coding tools you already use, so your agent can access docs without changing how you build.",
  },
  {
    question: "What kind of docs can my agent access?",
    answer: "Whatever is indexed on the server. The public instance serves FastAPI 0.95, 0.115 and 0.165; you can index any Git repository of Markdown docs at a pinned tag on your own instance.",
  },
  {
    question: "How good is the retrieval?",
    answer: "On a 40-question FastAPI benchmark, hybrid search plus cross-encoder reranking finds the right page in the top 5 for 93% of questions (MRR 0.83). Scoping to a version removes wrong-version passages entirely: 64% to 0%.",
  },
  {
    question: "Is Oz open source?",
    answer: "Yes. The retrieval engine, MCP server, evaluation and this site live in one repository on GitHub, and the whole stack runs with docker compose.",
  },
];

export const privacySections = [
  ['1. Who runs Oz', ['Oz (tryoz.dev) is an open-source project run by Dharun Sivakumar. You can reach me at hey.dharunsivakumar@gmail.com with any question about this policy.']],
  ['2. No accounts, no tracking', ['Oz has no sign-up, no accounts and no payments. The site sets no tracking cookies and loads no analytics or advertising scripts.']],
  ['3. What reaches the server', ['When you search in the playground or your agent calls the MCP server, the server receives your query, the library and version you chose, and normal request details such as your IP address and browser user agent. These are used only to answer the request.']],
  ['4. Logs', ['The web server may keep short-lived technical logs (time, path, status code, IP address) to keep the service running and to stop abuse. Logs are not sold, shared for marketing or used to build profiles, and are deleted on a rolling basis.']],
  ['5. Documentation content', ['The indexed documentation comes from public Git repositories, pinned to a specific tag or commit. Each search result links back to its source. Oz does not index private code.']],
  ['6. Messages you send', ['If you email me, I use your message and address only to reply. The contact form on this site does not send anything itself; it opens your own email app.']],
  ['7. Third parties', ['The server is hosted on Amazon Web Services and fonts are served by Google Fonts, which may see your IP address when your browser loads them. No other third party receives data from Oz.']],
  ['8. Changes', ['If this policy changes, the new version will be posted here with a new date.']],
];

export const termsSections = [
  ['1. The service', ['Oz is a free, open-source documentation search and MCP server for AI coding agents, provided by Dharun Sivakumar. By using tryoz.dev or its MCP endpoint you agree to these terms.']],
  ['2. Fair use', ['Please use Oz for normal development work. Do not try to overload or attack the service, get around rate limits, scrape it in bulk, or use it to break the law. Access may be limited or blocked for traffic that harms the service for others.']],
  ['3. Documentation content', ['Search results are passages from third-party open-source documentation and remain under their original licences. Each result links to its source so you can check it and respect that licence.']],
  ['4. No guarantees', ['Oz is provided as is, without warranties of any kind. Results can be incomplete, out of date or wrong, and your AI agent can still make mistakes. Review generated code before you use it.']],
  ['5. Availability', ['Oz is a personal project. It may change, pause or stop at any time, and there is no uptime guarantee. You can run your own copy from the GitHub repository.']],
  ['6. Open-source code', ['The Oz source code is published on GitHub under the licence stated in its repository. These terms cover the hosted service at tryoz.dev, not your own copies.']],
  ['7. Liability', ['To the extent the law allows, the author is not liable for any loss or damage that comes from using Oz or relying on its results.']],
  ['8. Changes and contact', ['These terms may be updated; the latest version is always on this page. Questions: hey.dharunsivakumar@gmail.com.']],
];

