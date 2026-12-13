import { useState } from 'react';
import Layout from '../components/Layout';
import { githubURL } from '../data/siteData';

const contactEmail = 'hey.dharunsivakumar@gmail.com';

const contactFaqs = [
  {
    question: 'What should I contact Oz about?',
    answer:
      'A library or version you want indexed, trouble connecting your coding agent, a retrieval result that looks wrong, or running Oz on your own infrastructure.',
  },
  {
    question: 'Is Oz free?',
    answer: 'Yes. The public server is free to use and the whole stack is open source, so you can also run it yourself.',
  },
  {
    question: 'Can you index a library for me?',
    answer:
      'Send the repository URL and the versions you use. Any Git repository of Markdown or MDX docs can be indexed at a pinned tag.',
  },
  {
    question: 'Which coding agents can use Oz?',
    answer:
      'Any MCP-capable tool: Claude Code, Cursor, Codex, VS Code, Windsurf and others. Setup snippets are in the docs.',
  },
  {
    question: 'What details should I include in my message?',
    answer:
      'The library and version, the agent or editor you use, and for retrieval issues the exact query and the result you expected.',
  },
];

function ContactFaqItem({ item, isOpen, onToggle, index }) {
  return (
    <button
      type="button"
      className={`contact-faq-item ${isOpen ? 'open' : ''}`}
      onClick={onToggle}
      aria-expanded={isOpen}
      aria-controls={`contact-faq-answer-${index}`}
    >
      <span className="contact-faq-question">
        {item.question}
        <span className="contact-faq-toggle" aria-hidden="true">
          {isOpen ? '−' : '+'}
        </span>
      </span>
      <span className="contact-faq-answer" id={`contact-faq-answer-${index}`}>
        {item.answer}
      </span>
    </button>
  );
}

export default function ContactPage() {
  const [openIndex, setOpenIndex] = useState(-1);
  const [form, setForm] = useState({ name: '', email: '', message: '' });
  const [error, setError] = useState('');

  const update = (field) => (event) => setForm((current) => ({ ...current, [field]: event.target.value }));

  // No third-party form service: the message opens in the sender's own mail app.
  function handleSubmit(event) {
    event.preventDefault();
    const name = form.name.trim();
    const message = form.message.trim();
    if (!name || !message) {
      setError('Please add your name and a message.');
      return;
    }
    setError('');
    const body = `${message}

— ${name}${form.email.trim() ? ` (${form.email.trim()})` : ''}`;
    window.location.href = `mailto:${contactEmail}?subject=${encodeURIComponent(`Oz: message from ${name}`)}&body=${encodeURIComponent(body)}`;
  }

  return (
    <Layout cta={false}>
      <div className="contact-page">
        <section className="contact-section contact-section-top">
          <div className="site-shell contact-shell">
            <div className="contact-frame">
              <div className="contact-copy-column">
                <div className="contact-copy-panel">
                  <p className="eyebrow">CONTACT</p>
                  <h1>Get in touch</h1>
                  <p>
                    Oz is built and run by Dharun Sivakumar. Ask for a library to be indexed, report a search result that
                    looks wrong, or just say hello.
                  </p>
                </div>

                <div className="contact-meta-panel">
                  <h2>Reach me</h2>
                  <div className="contact-list">
                    <a href={`mailto:${contactEmail}`}>
                      <span className="contact-list-icon" aria-hidden="true"><svg viewBox="0 0 24 24" role="presentation" focusable="false"><path d="M4.5 6.5h15a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Z" fill="none" stroke="currentColor" strokeWidth="1.6" /><path d="m5.5 8 6.5 5 6.5-5" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.6" /></svg></span>
                      {contactEmail}
                    </a>
                    <a href={`${githubURL}/issues`} target="_blank" rel="noreferrer">
                      <span className="contact-list-icon" aria-hidden="true"><svg viewBox="0 0 24 24" role="presentation" focusable="false"><path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.89 1.53 2.34 1.09 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.02a9.56 9.56 0 0 1 5 0c1.91-1.29 2.75-1.02 2.75-1.02.55 1.38.2 2.4.1 2.65.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.69-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2Z" fill="currentColor" /></svg></span>
                      Open an issue on GitHub
                    </a>
                  </div>
                </div>
              </div>

              <form className="contact-form contact-form-split" id="contact-form" onSubmit={handleSubmit}>
                <label className="contact-field">
                  <span>Name</span>
                  <input type="text" placeholder="Jane Smith" autoComplete="name" value={form.name} onChange={update('name')} required />
                </label>

                <label className="contact-field">
                  <span>Email (optional)</span>
                  <input type="email" placeholder="jane@company.com" autoComplete="email" value={form.email} onChange={update('email')} />
                </label>

                <label className="contact-field contact-field-message">
                  <span>Message</span>
                  <textarea placeholder="Which library, which version, what went wrong…" value={form.message} onChange={update('message')} required />
                </label>

                <button type="submit">Open in my email app</button>

                <p className={`contact-form-status ${error ? 'error' : ''}`} role={error ? 'alert' : 'status'} aria-live="polite">
                  {error || 'Opens a pre-filled email. Nothing is sent from this page.'}
                </p>
              </form>
            </div>
          </div>
        </section>

        <section className="contact-faq-section">
          <div className="site-shell contact-shell contact-faq-grid">
            <div className="contact-faq-copy">
              <p className="eyebrow">FAQ</p>
              <h2>Frequently asked questions</h2>
              <p>Everything you need to know to get started.</p>
            </div>

            <div className="contact-faq-list">
              {contactFaqs.map((item, index) => (
                <ContactFaqItem
                  key={item.question}
                  item={item}
                  index={index}
                  isOpen={openIndex === index}
                  onToggle={() => setOpenIndex(openIndex === index ? -1 : index)}
                />
              ))}
            </div>
          </div>
        </section>
      </div>
    </Layout>
  );
}
