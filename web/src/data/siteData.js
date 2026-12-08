export const docsURL = '/docs';
export const playgroundURL = '/playground';
export const githubURL = 'https://github.com/dharunvs/tryoz';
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
    key: 'build',
    label: 'SETUP',
    title: 'Run the setup command',
    description: 'Start Oz from your terminal with one command.',
    command: 'npx tryoz setup',
    postDescription: 'Oz checks your environment and prepares the MCP configuration.',
    image: '/images/tryoz-terminal-feature.webp?v=5',
  },
  {
    key: 'deploy',
    label: 'AGENT',
    title: 'Choose your coding agent',
    description:
      'Select the agent or editor you want to connect. Use Oz with Claude, Cursor, Codex, VS Code, or any MCP-ready coding tool.',
    image: '/images/tryoz-agent-feature.webp?v=6',
  },
  {
    key: 'scale',
    label: 'CONFIRM',
    title: 'Allow the configuration changes',
    description:
      'Review the setup changes and approve them. Oz finishes the MCP setup so your agent can start using updated docs.',
    image: '/images/tryoz-confirm-feature.webp?v=3',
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
    description: 'Run npx tryoz setup in your terminal to instantly connect Oz with your favorite AI coding agent.',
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
    description: 'Connect docs, repos, READMEs, and API references as fresh context agents can query.',
  },
  {
    key: 'live-indexing',
    label: 'TRACK',
    title: 'View live indexing',
    description: 'Track crawls, parsed pages, ranked snippets, and publish status for each library.',
  },
  {
    key: 'ask-docs',
    label: 'QUERY',
    title: 'Ask docs by choosing a library',
    description: 'Return relevant snippets with source paths instead of relying on stale model memory.',
  },
  {
    key: 'mcp-endpoint',
    label: 'CONNECT',
    title: 'Copy paste mcp for any agent Claude',
    description: 'Expose the same library context through one endpoint for agent clients like Claude and Cursor.',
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
    answer: "On a 40-question FastAPI benchmark, hybrid search plus cross-encoder reranking finds the right page in the top 5 for 93% of questions (MRR 0.83). Scoping to a version removes wrong-version passages entirely: 69% to 0%.",
  },
  {
    question: "Is Oz open source?",
    answer: "Yes. The retrieval engine, MCP server, evaluation and this site live in one repository on GitHub, and the whole stack runs with docker compose.",
  },
];

export const privacySections = [
  ['1. Overview', ['Oz provides documentation context for AI coding agents. This policy explains the basic information we collect and how we use it to run, improve, and protect the service.']],
  ['2. Information we collect', ['We may collect account details, contact information, billing details, product usage, device data, support messages, and configuration details you choose to provide.']],
  ['3. Docs and agent context', ['Oz may process documentation sources, project settings, MCP configuration details, prompts, queries, logs, and related metadata so your agent can retrieve useful context.']],
  ['4. How we use information', ['We use information to provide Oz, manage accounts and plans, process payments, improve reliability, answer support requests, prevent abuse, and understand product performance.']],
  ['5. How we share information', ['We do not sell your personal information. We may share limited information with service providers, payment processors, hosting providers, analytics tools, or when required by law.']],
  ['6. Security and retention', ['We use reasonable safeguards to protect data and keep it only as long as needed for the service, support, legal requirements, or the retention period included in your plan.']],
  ['7. Your choices', ['You can request access, correction, deletion, or export of your information where available. You can also control cookies and account settings through your browser or account tools.']],
  ['8. Updates', ['We may update this policy as Oz changes. When updates are important, we will make the revised policy available with a new effective date.']],
];

export const termsSections = [
  ['1. Using Oz', ['Oz helps AI coding agents access documentation context through MCP-ready workflows. By using Oz, you agree to use the service responsibly and follow these terms.']],
  ['2. Accounts', ['You are responsible for your account, API keys, team access, and any activity under your login. Keep your credentials secure and use accurate account information.']],
  ['3. Plans and billing', ['Oz may offer free, paid, and custom plans. Paid plans require valid billing information, and plan limits such as agent runs, team members, and retention may vary by plan.']],
  ['4. Acceptable use', ['Do not misuse Oz, attempt unauthorized access, disrupt the service, upload harmful content, bypass limits, or use the service in a way that violates laws or others rights.']],
  ['5. Agent output', ['Oz provides documentation context, but your AI agent may still make mistakes. You are responsible for reviewing generated code, outputs, and changes before using them.']],
  ['6. Content and integrations', ['You keep ownership of the content and configuration you provide. Third-party tools, models, editors, and integrations are governed by their own terms and availability.']],
  ['7. Service changes', ['We may improve, change, pause, or discontinue parts of Oz over time. We aim to keep the service reliable, but we cannot guarantee uninterrupted access.']],
  ['8. Liability and updates', ['Oz is provided as available. To the extent allowed by law, our liability is limited. We may update these terms as the product evolves and will make the latest version available on the site.']],
];

