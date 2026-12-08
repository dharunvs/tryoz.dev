import { useRef, useState } from 'react';
import Layout from '../components/Layout';

const initialFormValues = {
  name: '',
  email: '',
  phone: '',
  message: '',
};

const googleFormResponseUrl =
  'https://docs.google.com/forms/d/e/1FAIpQLSduUZO5ZDvr13pnzCZBf8AZvwk4buY7XjgEUUhzCJaWPbq5Yg/formResponse';

const googleFormFields = {
  name: 'entry.619098268',
  email: 'entry.353966265',
  phone: 'entry.501785526',
  message: 'entry.2120357351',
};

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
  const [formValues, setFormValues] = useState(initialFormValues);
  const [submitState, setSubmitState] = useState({
    status: 'idle',
    message: '',
  });
  const hasPendingGoogleSubmitRef = useRef(false);
  const isSubmitting = submitState.status === 'submitting';

  function handleInputChange(event) {
    const { value } = event.target;
    const fieldName = event.target.dataset.field;

    if (!fieldName) {
      return;
    }

    setFormValues((currentValues) => ({
      ...currentValues,
      [fieldName]: value,
    }));
  }

  function handleSubmit(event) {
    const payload = {
      name: formValues.name.trim(),
      email: formValues.email.trim(),
      phone: formValues.phone.trim(),
      message: formValues.message.trim(),
    };

    if (!payload.name || !payload.email || !payload.message) {
      event.preventDefault();
      setSubmitState({
        status: 'error',
        message: 'Please add your name, email, and message.',
      });
      return;
    }

    setFormValues(payload);
    hasPendingGoogleSubmitRef.current = true;
    setSubmitState({
      status: 'submitting',
      message: 'Sending...',
    });
  }

  function handleGoogleFormLoad() {
    if (!hasPendingGoogleSubmitRef.current) {
      return;
    }

    hasPendingGoogleSubmitRef.current = false;
    setFormValues(initialFormValues);
    setSubmitState({
      status: 'success',
      message: 'Thanks. Your message has been submitted.',
    });
  }

  return (
    <Layout
      cta={false}
    >
      <div className="contact-page">
        <section className="contact-section contact-section-top">
          <div className="site-shell contact-shell">
            <div className="contact-frame">
              <div className="contact-copy-column">
                <div className="contact-copy-panel">
                  <p className="eyebrow">CONTACT US</p>
                  <h1>Get in Touch</h1>
                  <p>We&apos;d love to hear from you. Send us a message and we&apos;ll respond as soon as possible.</p>
                </div>

                <div className="contact-meta-panel">
                  <h2>Contact</h2>
                  <div className="contact-list">
                    <a href="mailto:hello@hiringbae.com">
                      <span className="contact-list-icon" aria-hidden="true">
                        <svg viewBox="0 0 24 24" role="presentation" focusable="false">
                          <path
                            d="M4.5 6.5h15a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Z"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.6"
                          />
                          <path
                            d="m5.5 8 6.5 5 6.5-5"
                            fill="none"
                            stroke="currentColor"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="1.6"
                          />
                        </svg>
                      </span>
                      hello@hiringbae.com
                    </a>
                    <a
                      className="contact-schedule-link"
                      href="https://cal.com/sricharan/30min"
                      target="_blank"
                      rel="noreferrer"
                    >
                      <span className="contact-list-icon" aria-hidden="true">
                        <svg viewBox="0 0 525.8 535.73" role="presentation" focusable="false">
                          <path
                            d="M443.74,337.62l-27.16,47.05a139.52,139.52,0,0,1-120.82,69.75H241.43a139.52,139.52,0,0,1-120.82-69.75L93.45,337.62a139.52,139.52,0,0,1,0-139.51l27.16-47.05A139.53,139.53,0,0,1,241.43,81.3h54.33a139.53,139.53,0,0,1,120.82,69.76l27.16,47.05a139.23,139.23,0,0,1,8.55,17.55c0,.12.09.23.13.35a102.15,102.15,0,0,0,44.33-18.24c0-.14-.08-.28-.13-.43a237.8,237.8,0,0,0-33.29-67.58,240.67,240.67,0,0,0-52-53.48A239.3,239.3,0,0,0,98.65,437.08a239.43,239.43,0,0,0,398-98.69c.05-.15.09-.29.13-.43a102.15,102.15,0,0,0-44.33-18.24c0,.12-.09.23-.13.35A139.23,139.23,0,0,1,443.74,337.62Z"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="28"
                            strokeLinejoin="round"
                          />
                          <path
                            d="M360.4,347.4c-17,15.09-38.21,33.87-76.78,33.87h-23c-27.88,0-53.23-10.12-71.37-28.49-17.72-17.94-27.48-42.5-27.48-69.16V252.11c0-26.66,9.76-51.22,27.48-69.16,18.14-18.37,43.49-28.49,71.37-28.49h23c38.57,0,59.76,18.78,76.78,33.87,17.65,15.65,32.9,29.16,73.52,29.16a116.05,116.05,0,0,0,18.5-1.48c0-.12-.08-.23-.13-.35a139.23,139.23,0,0,0-8.55-17.55l-27.16-47.05A139.53,139.53,0,0,0,295.76,81.3H241.43a139.53,139.53,0,0,0-120.82,69.76L93.45,198.11a139.52,139.52,0,0,0,0,139.51l27.16,47.05a139.52,139.52,0,0,0,120.82,69.75h54.33a139.52,139.52,0,0,0,120.82-69.75l27.16-47.05a139.23,139.23,0,0,0,8.55-17.55c0-.12.09-.23.13-.35a116.05,116.05,0,0,0-18.5-1.48C393.3,318.24,378.05,331.75,360.4,347.4Z"
                            fill="currentColor"
                          />
                          <path
                            d="M283.62,183h-23c-42.42,0-70.3,30.3-70.3,69.09v31.51c0,38.79,27.88,69.09,70.3,69.09h23c61.82,0,57-63,150.3-63a144.19,144.19,0,0,1,26.37,2.41,139.36,139.36,0,0,0,0-48.46,143.32,143.32,0,0,1-26.37,2.42C340.59,246.05,345.44,183,283.62,183Z"
                            fill="currentColor"
                          />
                          <path
                            d="M513.91,315.13a130.21,130.21,0,0,0-53.62-23c0,.16-.05.32-.08.47a138.46,138.46,0,0,1-7.79,27.16A102.15,102.15,0,0,1,496.75,338c0,.14-.08.28-.13.43A237.8,237.8,0,0,1,463.33,406a240.67,240.67,0,0,1-52,53.48A239.3,239.3,0,0,1,98.65,98.65a239.43,239.43,0,0,1,398,98.69c.05.15.09.29.13.43A102.15,102.15,0,0,1,452.42,216a139.36,139.36,0,0,1,7.8,27.18c0,.15,0,.3.07.44a129.94,129.94,0,0,0,53.62-23c15.29-11.31,12.33-24.09,10-31.65C490.22,79.52,388.33,0,267.86,0,119.93,0,0,119.93,0,267.86S119.93,535.73,267.86,535.73c120.47,0,222.36-79.52,256-188.94C526.24,339.23,529.2,326.45,513.91,315.13Z"
                            fill="currentColor"
                          />
                        </svg>
                      </span>
                      Calendly
                    </a>
                  </div>
                </div>

                <div className="contact-follow-panel">
                  <h2>Follow us</h2>
                  <div className="contact-socials" aria-label="Social links">
                    <a
                      href="https://www.linkedin.com/company/hiringbae"
                      target="_blank"
                      rel="noreferrer"
                      aria-label="LinkedIn"
                    >
                      in
                    </a>
                    <a href="https://x.com/hiringbae" target="_blank" rel="noreferrer" aria-label="X">
                      X
                    </a>
                  </div>
                </div>
              </div>

              <form
                action={googleFormResponseUrl}
                className="contact-form contact-form-split"
                id="contact-form"
                method="POST"
                onSubmit={handleSubmit}
                target="hidden-google-form-target"
              >
                <input type="hidden" name="fvv" value="1" />
                <input type="hidden" name="pageHistory" value="0" />
                <input type="hidden" name="submissionTimestamp" value="-1" />

                <label className="contact-field">
                  <span>Name</span>
                  <input
                    type="text"
                    name={googleFormFields.name}
                    data-field="name"
                    placeholder="Jane Smith"
                    autoComplete="name"
                    value={formValues.name}
                    onChange={handleInputChange}
                    required
                  />
                </label>

                <label className="contact-field">
                  <span>Email</span>
                  <input
                    type="email"
                    name={googleFormFields.email}
                    data-field="email"
                    placeholder="jane@company.com"
                    autoComplete="email"
                    value={formValues.email}
                    onChange={handleInputChange}
                    required
                  />
                </label>

                <label className="contact-field">
                  <span>Phone Number</span>
                  <input
                    type="tel"
                    name={googleFormFields.phone}
                    data-field="phone"
                    placeholder="+1 (444) 555-2152"
                    autoComplete="tel"
                    value={formValues.phone}
                    onChange={handleInputChange}
                  />
                </label>

                <label className="contact-field contact-field-message">
                  <span>Message</span>
                  <textarea
                    name={googleFormFields.message}
                    data-field="message"
                    placeholder="Your message"
                    value={formValues.message}
                    onChange={handleInputChange}
                    required
                  />
                </label>

                <button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Sending...' : 'Submit'}
                </button>

                <p
                  className={`contact-form-status ${submitState.status}`}
                  role={submitState.status === 'error' ? 'alert' : 'status'}
                  aria-live="polite"
                >
                  {submitState.message}
                </p>

                <iframe
                  className="contact-hidden-frame"
                  name="hidden-google-form-target"
                  onLoad={handleGoogleFormLoad}
                  title="Contact form submission"
                />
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
