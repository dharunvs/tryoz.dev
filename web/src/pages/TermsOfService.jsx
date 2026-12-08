import Layout from '../components/Layout';
import { termsSections } from '../data/siteData';

export default function TermsOfServicePage() {
  return (
    <Layout>
      <section className="page-hero legal-hero">
        <div className="site-shell narrow">
          <p className="eyebrow">Terms of Service</p>
          <h1>Terms of Service</h1>
          <p>Last updated: Apr 26, 2026</p>
        </div>
      </section>
      <section className="legal-section">
        <div className="site-shell legal-copy">
          {termsSections.map(([title, paragraphs]) => (
            <section key={title}>
              <h2>{title}</h2>
              {paragraphs.map((paragraph) => (
                <p key={paragraph}>{paragraph}</p>
              ))}
            </section>
          ))}
        </div>
      </section>
    </Layout>
  );
}
