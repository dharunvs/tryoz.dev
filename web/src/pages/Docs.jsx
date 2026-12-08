import { useEffect, useMemo, useRef, useState } from 'react';
import Layout from '../components/Layout';
import DocsContent from '../components/docs/DocsContent';
import { DOC_DEFAULT_SECTION, DOC_PAGE_TOC, DOC_SECTION_GROUPS, DOC_SECTIONS, getDocGroup, getDocSection } from '../data/docs';

const DOCS_ORIGIN = window.location.origin;

function sectionFromPath() {
  const [, section] = window.location.pathname.split('/').filter(Boolean);
  return section || DOC_DEFAULT_SECTION;
}

function validSectionId(sectionId) {
  return DOC_SECTIONS.some((section) => section.id === sectionId) ? sectionId : DOC_DEFAULT_SECTION;
}

function markdownPath(sectionId) {
  return `/docs/${sectionId}.md`;
}

function publicMarkdownURL(sectionId) {
  return `${DOCS_ORIGIN}${markdownPath(sectionId)}`;
}

function llmPrompt(sectionId) {
  return `Read from ${publicMarkdownURL(sectionId)} so I can ask questions about it.`;
}

function chatGPTURL(sectionId) {
  return `https://chatgpt.com/?q=${encodeURIComponent(llmPrompt(sectionId))}`;
}

function claudeURL(sectionId) {
  return `https://claude.ai/new?q=${encodeURIComponent(llmPrompt(sectionId))}`;
}

async function copyText(value) {
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    await navigator.clipboard.writeText(value);
    return;
  }

  const textarea = document.createElement('textarea');
  textarea.value = value;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.top = '-1000px';
  textarea.style.left = '-1000px';
  document.body.appendChild(textarea);
  textarea.focus();
  textarea.select();
  document.execCommand('copy');
  document.body.removeChild(textarea);
}

function DocsPageActions({ sectionId }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const rootRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;

    function closeOnOutsideClick(event) {
      if (!rootRef.current?.contains(event.target)) setOpen(false);
    }

    function closeOnEscape(event) {
      if (event.key === 'Escape') setOpen(false);
    }

    document.addEventListener('mousedown', closeOnOutsideClick);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('mousedown', closeOnOutsideClick);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, [open]);

  async function copyMarkdown() {
    const response = await fetch(markdownPath(sectionId));
    const markdown = await response.text();
    await copyText(markdown);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1400);
  }

  return (
    <div className="docs-page-actions" ref={rootRef}>
      <button type="button" className="docs-copy-main" onClick={() => void copyMarkdown()}>
        {copied ? 'Copied' : 'Copy page'}
      </button>
      <button
        type="button"
        className="docs-copy-toggle"
        aria-label="Open page actions"
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        {open ? '^' : 'v'}
      </button>

      {open ? (
        <div className="docs-page-actions-menu" role="menu">
          <button type="button" role="menuitem" onClick={() => void copyMarkdown()}>
            <strong>Copy page</strong>
            <span>Copy page as Markdown for LLMs</span>
          </button>
          <a href={markdownPath(sectionId)} target="_blank" rel="noreferrer" role="menuitem">
            <strong>View as Markdown</strong>
            <span>View this page as plain text</span>
          </a>
          <a href={chatGPTURL(sectionId)} target="_blank" rel="noreferrer" role="menuitem">
            <strong>Open in ChatGPT</strong>
            <span>{llmPrompt(sectionId)}</span>
          </a>
          <a href={claudeURL(sectionId)} target="_blank" rel="noreferrer" role="menuitem">
            <strong>Open in Claude</strong>
            <span>{llmPrompt(sectionId)}</span>
          </a>
        </div>
      ) : null}
    </div>
  );
}

function DocsSidebar({ activeSectionId, navOpen, onClose, onNavigate }) {
  return (
    <aside className={`docs-sidebar ${navOpen ? 'docs-sidebar-open' : ''}`} aria-label="Docs Navigation">
      <div className="docs-sidebar-mobile-head">
        <span className="docs-sidebar-brand">
          <img src="/images/Asset%204.png" alt="" />
          OZ Docs
        </span>
        <button type="button" onClick={onClose} aria-label="Close documentation navigation">
          <span />
          <span />
        </button>
      </div>
      <nav>
        {DOC_SECTION_GROUPS.map((group) => (
          <section className="docs-nav-group" key={group.title}>
            <p className="docs-sidebar-title">{group.title}</p>
            <ul className="docs-toc">
              {group.items.map((section) => (
                <li key={section.id}>
                  <a
                    href={`/docs/${section.id}`}
                    className={activeSectionId === section.id ? 'docs-link-active' : ''}
                    onClick={(event) => onNavigate(event, section.id)}
                  >
                    {section.label}
                  </a>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </nav>
    </aside>
  );
}

function DocsOnThisPage({ sectionId }) {
  const items = DOC_PAGE_TOC[sectionId] || [];

  if (!items.length) return null;

  return (
    <aside className="docs-on-page" aria-label="On this page">
      <p>On this page</p>
      <nav>
        <ul>
          {items.map((item) => (
            <li key={item.id}>
              <a href={`#${item.id}`}>{item.label}</a>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  );
}

export default function DocsPage() {
  const [sectionId, setSectionId] = useState(() => validSectionId(sectionFromPath()));
  const [navOpen, setNavOpen] = useState(false);
  const activeSection = getDocSection(sectionId);
  const activeGroup = getDocGroup(sectionId);
  const activeNav = useMemo(
    () => ({
      group: activeGroup?.title || 'Docs',
      label: activeSection?.label || 'Introduction',
    }),
    [activeGroup, activeSection],
  );

  useEffect(() => {
    const rawSection = sectionFromPath();
    const nextSection = validSectionId(rawSection);
    setSectionId(nextSection);

    if (rawSection !== nextSection) {
      window.history.replaceState({}, '', `/docs/${nextSection}`);
    }
  }, []);

  useEffect(() => {
    function handlePopState() {
      setSectionId(validSectionId(sectionFromPath()));
    }

    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    document.title = `${activeNav.label} — Oz Docs`;
  }, [activeNav.label]);

  useEffect(() => {
    if (!window.location.hash) {
      window.scrollTo({ top: 0, behavior: 'auto' });
      return undefined;
    }

    const timeoutId = window.setTimeout(() => {
      document.getElementById(window.location.hash.slice(1))?.scrollIntoView({ block: 'start' });
    }, 30);
    return () => window.clearTimeout(timeoutId);
  }, [sectionId]);

  useEffect(() => {
    if (!navOpen) return undefined;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [navOpen]);

  function handleSectionNavigate(event, nextSectionId) {
    event.preventDefault();
    const nextPath = `/docs/${nextSectionId}`;
    window.history.pushState({}, '', nextPath);
    setSectionId(nextSectionId);
    setNavOpen(false);
  }

  return (
    <Layout cta={false}>
      <section className="docs-page" aria-label="Documentation">
        <div className="docs-mobile-crumb">
          <button type="button" onClick={() => setNavOpen(true)} aria-label="Open documentation navigation">
            <span />
            <span />
            <span />
          </button>
          <span>{activeNav.group}</span>
          <em>/</em>
          <strong>{activeNav.label}</strong>
        </div>

        {navOpen ? (
          <button
            type="button"
            className="docs-sidebar-backdrop"
            aria-label="Close documentation navigation"
            onClick={() => setNavOpen(false)}
          />
        ) : null}

        <div className="docs-shell">
          <DocsSidebar
            activeSectionId={sectionId}
            navOpen={navOpen}
            onClose={() => setNavOpen(false)}
            onNavigate={handleSectionNavigate}
          />
          <article className="docs-main">
            <DocsPageActions sectionId={sectionId} />
            <DocsContent sectionId={sectionId} />
          </article>
          <DocsOnThisPage sectionId={sectionId} />
        </div>
      </section>
    </Layout>
  );
}
