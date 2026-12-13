import { useEffect, useMemo, useRef, useState } from 'react';
import { benefits, faqs, featureSteps, howSteps, useCases } from '../data/siteData';
import { SectionHeading } from './Layout';
import { DeveloperFriendlyVisual, DocsIndexedVisual, AlwaysUpdatedVisual } from './BenefitVisuals';
import { AskVisual, ClientsVisual, ConnectVisual } from './QuickStartVisuals';
import { IndexDocsVisual, AskDocsVisual, LiveIndexingVisual, McpEndpointVisual } from './ContextVisuals';

function repeated(items, times = 3) {
  return Array.from({ length: times }).flatMap(() => items);
}

function CopyCommandBlock({ command }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      let didCopy = false;

      if (navigator.clipboard?.writeText && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(command);
          didCopy = true;
        } catch (error) {
          didCopy = false;
        }
      }

      if (!didCopy) {
        const textarea = document.createElement('textarea');
        textarea.value = command;
        textarea.setAttribute('readonly', '');
        textarea.style.position = 'fixed';
        textarea.style.top = '-1000px';
        textarea.style.left = '-1000px';
        document.body.appendChild(textarea);
        textarea.focus();
        textarea.select();

        didCopy = document.execCommand('copy');
        document.body.removeChild(textarea);
      }

      if (!didCopy) {
        throw new Error('Copy command failed.');
      }

      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      setCopied(false);
    }
  };

  return (
    <div className="command-block">
      <code>
        <span className="prompt">$</span> {command}
      </code>
      <button
        type="button"
        onClick={handleCopy}
        className="copy-btn"
        aria-label={copied ? 'Command copied' : 'Copy command'}
        title={copied ? 'Copied' : 'Copy command'}
      >
        {copied ? (
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#10B981" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="20 6 9 17 4 12" />
          </svg>
        ) : (
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
          </svg>
        )}
      </button>
    </div>
  );
}

export function AgentPanel({ caseItem = useCases[0] }) {
  return (
    <div className="agent-stage" aria-live="polite">
      <img className="agent-stage-image" src="/images/ChatGPT_Image_Jun_16_2026_at_04_10_16_PM.webp" alt="" aria-hidden="true" />
      <div className="agent-card-image-wrapper" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
        {caseItem.key === 'index-docs' && <IndexDocsVisual />}
        {caseItem.key === 'live-indexing' && <LiveIndexingVisual />}
        {caseItem.key === 'ask-docs' && <AskDocsVisual />}
        {caseItem.key === 'mcp-endpoint' && <McpEndpointVisual />}
      </div>
    </div>
  );
}

export function FeatureShowcase() {
  const [active, setActive] = useState(featureSteps[0].key);
  const refs = useRef(new Map());

  useEffect(() => {
    const update = () => {
      const section = document.getElementById('features');
      const stickyTopRaw = section ? getComputedStyle(section).getPropertyValue('--feature-stack-top') : '';
      const stickyTop = Number.parseFloat(stickyTopRaw) || 73;

      let current = featureSteps[0].key;

      featureSteps.forEach((step) => {
        const node = refs.current.get(step.key);
        if (!node) return;
        const rect = node.getBoundingClientRect();
        if (rect.top <= stickyTop + 1) {
          current = step.key;
        }
      });

      setActive(current);
    };

    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
    };
  }, []);

  const scrollToStep = (key) => {
    const node = refs.current.get(key);
    if (!node) return;

    const section = document.getElementById('features');
    const stickyTopRaw = section ? getComputedStyle(section).getPropertyValue('--feature-stack-top') : '';
    const stickyTop = Number.parseFloat(stickyTopRaw) || 73;
    const targetTop = node.getBoundingClientRect().top + window.pageYOffset - stickyTop;

    window.scrollTo({ top: targetTop, behavior: 'smooth' });
  };

  return (
    <section className="features-section" id="features">
      <div className="site-shell features-heading">
      <SectionHeading
        align="left"
        eyebrow="QUICKSTART"
        title="Install Oz in minutes"
        text={<>One command connects your agent. <br/> Then it looks up docs for the versions you actually use.</>}
      />
      </div>
      <div className="site-shell feature-grid">
        <aside className="feature-nav" aria-label="Workflow steps">
          <div className="feature-nav-inner">
            {featureSteps.map((step) => (
              <a
                key={step.key}
                href={`#feature-${step.key}`}
                className={active === step.key ? 'active' : '' }
                onClick={(event) => {
                  event.preventDefault();
                  scrollToStep(step.key);
                }}
              >
                <div className="nav-item-content">
                  <span />
                  {step.label}
                </div>
              </a>
            ))}
          </div>
        </aside>
        <div className="feature-panels">
          {featureSteps.map((step, index) => (
            <article
              className="feature-panel"
              id={`feature-${step.key}`}
              key={step.key}
              style={{ '--feature-index': index }}
              ref={(node) => {
                if (node) refs.current.set(step.key, node);
              }}
            >
              <div className="feature-panel-copy">
                <p className="eyebrow">{step.label}</p>
                <h3>{step.title}</h3>
                <p dangerouslySetInnerHTML={{ __html: step.description }} />
                {step.command && <CopyCommandBlock command={step.command} />}
                {step.postDescription && <p dangerouslySetInnerHTML={{ __html: step.postDescription }} />}
              </div>
              <div className="feature-panel-media qs-media" style={{ backgroundImage: `url('${step.bg}')` }}>
                {step.visual === 'connect' && <ConnectVisual />}
                {step.visual === 'clients' && <ClientsVisual />}
                {step.visual === 'ask' && <AskVisual />}
              </div>
            </article>
          ))}
          <div className="feature-stack-spacer" aria-hidden="true" />
        </div>
      </div>
    </section>
  );
}

export function BenefitsSection() {
  return (
    <section className="benefits-section" id="benefits">
      <div className="site-shell">
      <SectionHeading
        eyebrow="BENEFITS"
        title="Why developers use Oz"
        text="Give your coding agent the right documentation context, reduce wasted tokens, and generate code with version-aware accuracy."
        dark={false}
      />
        <div className="benefit-grid">
          {benefits.map((item) => (
            <article className="benefit-card" key={item.title}>
              <div className="benefit-card-text">
                <h3>{item.title}</h3>
                <p>{item.description}</p>
              </div>
              <div className="benefit-card-visual" style={{ backgroundImage: `url('${item.bg}')` }}>
                {item.title === 'Reduce token usage' && <DeveloperFriendlyVisual />}
                {item.title === 'Reduce hallucinations' && <DocsIndexedVisual />}
                {item.title === 'Version-aware docs' && <AlwaysUpdatedVisual />}
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

function UserPostCard({ item }) {
  return (
    <article className="integration-card" style={{ width: '400px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px', fontWeight: 'normal', backgroundColor: '#ffffff' }}>
      <div className="integration-top" style={{ borderBottom: 'none', paddingBottom: 0, marginBottom: 0, alignItems: 'center', justifyContent: 'flex-start' }}>
        <div style={{ width: '44px', height: '44px', borderRadius: '50%', backgroundColor: '#f0f0f0', border: '1px solid #e0e0e0', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#999" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
            <circle cx="12" cy="7" r="4"></circle>
          </svg>
        </div>
        <div style={{ marginLeft: '12px', textAlign: 'left' }}>
          <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 500 }}>{item.name}</h3>
          <p style={{ margin: 0, color: '#6f6f6f', fontSize: '0.9rem', fontWeight: 400 }}>{item.handle}</p>
        </div>
      </div>
      <p style={{ fontSize: '1.05rem', lineHeight: '1.6', margin: 0, color: 'var(--text)', fontWeight: 400 }}>"{item.comment}"</p>
    </article>
  );
}

export function UseCasesSection() {
  const [activeKey, setActiveKey] = useState(useCases[0].key);
  const active = useCases.find((item) => item.key === activeKey) ?? useCases[0];

  return (
    <section className="usecases-section" id="context">
      <div className="site-shell">
        <SectionHeading
          eyebrow="CONTEXT"
          title="Context for coding agents"
          text="Index your docs once, then serve source-backed snippets to Claude, Codex, Cursor, and any MCP client."
        />
        <div className="usecase-grid">
          <div className="usecase-column">
            {useCases.slice(0, 2).map((item) => (
              <button
                type="button"
                className={`usecase-card ${activeKey === item.key ? 'active' : ''}`}
                key={item.key}
                onClick={() => setActiveKey(item.key)}
              >
                <span>{item.label}</span>
                <strong>{item.title}</strong>
                <p>{item.description}</p>
              </button>
            ))}
          </div>
          <AgentPanel caseItem={active} />
          <div className="usecase-column usecase-column-right">
            {useCases.slice(2, 4).map((item) => (
              <button
                type="button"
                className={`usecase-card ${activeKey === item.key ? 'active' : ''}`}
                key={item.key}
                onClick={() => setActiveKey(item.key)}
              >
                <span>{item.label}</span>
                <strong>{item.title}</strong>
                <p>{item.description}</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export function HowItWorksSection() {
  return (
    <section className="how-section" id="how-it-works">
      <div className="site-shell">
        <SectionHeading
          eyebrow="HOW IT WORKS"
          title="Provide real context to your AI agent"
          text="Equip your AI coding agent with the latest library documentation in just a few simple steps."
        />
        <div className="how-steps">
          {howSteps.map((step) => (
            <article className="how-step" key={step.number}>
              <span>{step.number}</span>
              <h3>{step.title}</h3>
              <p>{step.description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

export function FaqSection() {
  const [open, setOpen] = useState(0);

  return (
    <section className="faq-section" id="faq">
      <div className="site-shell faq-grid">
        <SectionHeading
          eyebrow="FAQ"
          title="Frequently asked questions"
          text="Everything you need to know to get started."
          align="left"
        />
        <div className="faq-list">
          {faqs.map((faq, index) => (
            <button
              type="button"
              className={`faq-item ${open === index ? 'open' : ''}`}
              key={faq.question}
              onClick={() => setOpen(open === index ? -1 : index)}
              aria-expanded={open === index}
            >
              <span className="faq-question">
                {faq.question}
                <i>{open === index ? '−' : '+'}</i>
              </span>
              <span className="faq-answer">{faq.answer}</span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
