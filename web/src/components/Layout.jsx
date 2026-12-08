import { footerGroups, navLinks } from '../data/siteData';
import { ParticleLogo } from './ParticleLogo';

export function Logo() {
  return (
    <a className="logo" href="/" aria-label="Oz home">
      <img className="logo-mark" src="/images/Asset%204.png" alt="" aria-hidden="true" />
      <span className="logo-text">Oz</span>
    </a>
  );
}

export function ButtonLink({ children, href = '/contact', variant = 'light' }) {
  return (
    <a className={`button button-${variant}`} href={href}>
      {children}
    </a>
  );
}

export function Header({ ctaLabel = 'Try live search', ctaHref = '/playground' }) {
  return (
    <header className="site-header">
      <div className="site-shell header-shell">
        <Logo />
        <nav className="nav-links" aria-label="Main navigation">
          {navLinks.map((link) => (
            <a href={link.href} key={link.href}>
              {link.label}
            </a>
          ))}
        </nav>
        <ButtonLink href={ctaHref}>{ctaLabel}</ButtonLink>
      </div>
    </header>
  );
}

export function Footer({ cta = true }) {
  return (
    <footer className="footer">
      {cta ? (
        <section className="site-shell cta-banner">
          <img src="/images/ChatGPT_Image_Jun_16_2026_at_04_10_16_PM.webp" alt="" aria-hidden="true" />
          <div className="cta-content">
            <h2>Ready to give your agent the right context?</h2>
            <p>Free and open source. Connect your agent in one command.</p>
            <ButtonLink href="/playground">Try live search</ButtonLink>
          </div>
        </section>
      ) : null}

      <div className="site-shell footer-grid">
        <div className="footer-brand">
          <div className="footer-brand-content">
            <Logo />
            <p>The documentation MCP server for AI coding agents.</p>
            <hr className="brand-divider" />
            <form className="newsletter" onSubmit={(event) => event.preventDefault()}>
              <label htmlFor="newsletter-email">Subscribe to our weekly newsletter for regular product updates, guides, and AI insights.</label>
              <div className="newsletter-row">
                <input id="newsletter-email" type="email" placeholder="Your email" />
                <button type="submit">Submit</button>
              </div>
              <label className="check-row">
                <input type="checkbox" />
                <span>
                  By submitting, you agree to our <a href="/terms-of-service">Terms of Service</a> and{' '}
                  <a href="/privacy-policy">Privacy Policy</a>
                </span>
              </label>
            </form>
          </div>
        </div>

        {footerGroups.map((group) => (
          <div className="footer-links" key={group.title}>
            <h3>{group.title}</h3>
            {group.links.map((link) => (
              <a key={link.href} href={link.href}>
                {link.label}
              </a>
            ))}
          </div>
        ))}

        <div className="copyright">© 2026 Oz. All rights reserved.</div>
      </div>
      <a className="site-shell footer-huge-logo-wrapper" href="https://hiringbae.com" aria-label="Visit hiringbae.com">
        <ParticleLogo />
      </a>
    </footer>
  );
}

export default function Layout({ children, cta = true, headerCtaLabel, headerCtaHref }) {
  return (
    <>
      <Header ctaLabel={headerCtaLabel} ctaHref={headerCtaHref} />
      <main>{children}</main>
      <Footer cta={cta} />
    </>
  );
}

export function SectionHeading({ eyebrow, title, text, align = 'center', dark = true }) {
  return (
    <div className={`section-heading ${align === 'left' ? 'align-left' : ''} ${dark ? '' : 'light'}`}>
      {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
      <h2>{title}</h2>
      {text ? <p className="section-copy">{text}</p> : null}
    </div>
  );
}
