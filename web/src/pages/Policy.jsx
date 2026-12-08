import Layout from '../components/Layout';
import { privacySections } from '../data/siteData';

export default function PrivacyPolicyPage() {
  return (
    <Layout>
      <section className="page-hero legal-hero">
        <div className="site-shell narrow">
          <p className="eyebrow">Privacy Policy</p>
          <h1>Privacy Policy</h1>
          <p>Last updated: May 1, 2026</p>
        </div>
      </section>
      <section className="legal-section">
        <div className="site-shell legal-copy">
          {privacySections.map(([title, paragraphs]) => (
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
