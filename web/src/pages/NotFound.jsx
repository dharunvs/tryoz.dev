import Layout from '../components/Layout';

const links = [
  ['Home', '/', 'What Oz is and how it works'],
  ['Playground', '/playground', 'Search indexed docs at a version'],
  ['Docs', '/docs', 'Connect your coding agent'],
];

export default function NotFoundPage() {
  return (
    <Layout cta={false}>
      <section className="nf-page">
        <div className="site-shell nf-shell">
          <p className="eyebrow">404</p>
          <h1>This page isn&apos;t in the index</h1>
          <p className="nf-lead">
            The address <code>{window.location.pathname}</code> doesn&apos;t match any page. It may have moved, or the link
            may be mistyped.
          </p>
          <div className="nf-links">
            {links.map(([label, href, text]) => (
              <a key={href} className="nf-link" href={href}>
                <span className="nf-link-label">{label} →</span>
                <span>{text}</span>
              </a>
            ))}
          </div>
        </div>
      </section>
    </Layout>
  );
}
