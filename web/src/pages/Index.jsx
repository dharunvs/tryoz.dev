import { useEffect, useState } from 'react';
import { ButtonLink } from '../components/Layout';
import Layout from '../components/Layout';
import {
  BenefitsSection,
  FaqSection,
  FeatureShowcase,
  HowItWorksSection,
  UseCasesSection,
} from '../components/InteractiveSections';
import { HeroDashboardMockup } from '../components/HeroDashboardMockup';
import { BenchmarksSection, StatsStrip } from '../components/Benchmarks';
import { githubURL, mcpURL, playgroundURL } from '../data/siteData';
import '../dashboard.css';


const landingSectionIds = new Set(['features', 'benefits', 'benchmarks', 'how-it-works']);

function getLandingHashTarget() {
  const hash = window.location.hash.replace('#', '');
  if (!hash) return null;

  let id = hash;
  try {
    id = decodeURIComponent(hash);
  } catch {
    id = hash;
  }

  if (!landingSectionIds.has(id)) return null;

  return document.getElementById(id);
}

function scrollToLandingHash() {
  const target = getLandingHashTarget();
  if (!target) return;

  const headerHeight = document.querySelector('.site-header')?.getBoundingClientRect().height ?? 0;
  const targetTop = target.getBoundingClientRect().top + window.scrollY - headerHeight;
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  window.scrollTo({
    top: Math.max(0, targetTop),
    behavior: prefersReducedMotion ? 'auto' : 'smooth',
  });
}

function ConnectCommand() {
  const command = `claude mcp add --transport http oz ${mcpURL}`;
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };
  return (
    <div className="mcp-connect animate-fade-up delay-3">
      <span>$ {command}</span>
      <button type="button" onClick={copy}>{copied ? 'Copied' : 'Copy'}</button>
    </div>
  );
}

export default function IndexPage() {
  useEffect(() => {
    const scheduledTimeouts = new Set();
    let frameId = 0;

    const scheduleHashScroll = () => {
      window.cancelAnimationFrame(frameId);
      scheduledTimeouts.forEach((timeoutId) => window.clearTimeout(timeoutId));
      scheduledTimeouts.clear();

      frameId = window.requestAnimationFrame(() => {
        window.requestAnimationFrame(scrollToLandingHash);
      });

      [150, 450].forEach((delay) => {
        const timeoutId = window.setTimeout(() => {
          scheduledTimeouts.delete(timeoutId);
          scrollToLandingHash();
        }, delay);
        scheduledTimeouts.add(timeoutId);
      });
    };

    scheduleHashScroll();
    window.addEventListener('hashchange', scheduleHashScroll);

    return () => {
      window.cancelAnimationFrame(frameId);
      scheduledTimeouts.forEach((timeoutId) => window.clearTimeout(timeoutId));
      window.removeEventListener('hashchange', scheduleHashScroll);
    };
  }, []);

  return (
    <Layout>
      <section className="hero-section">
        <div className="site-shell hero-grid" style={{ minHeight: 'auto', marginBottom: '40px' }}>
          <div className="hero-copy">
            <p className="eyebrow animate-fade-up">MCP DOCS FOR AGENTS</p>
            <h1 className="animate-fade-up delay-1">Give your AI agent<br />the right docs</h1>
            <p className="animate-fade-up delay-2">
              Oz serves the docs for the exact library version your project uses, <br /> over MCP, with a source link for every passage.
            </p>
            <div className="button-row animate-fade-up delay-3">
              <ButtonLink href={playgroundURL}>Try live search</ButtonLink>
              <ButtonLink href={githubURL} variant="dark">View on GitHub</ButtonLink>
            </div>
            <ConnectCommand />
          </div>
        </div>
        <div className="hero-dashboard-wrapper" style={{ maxWidth: '1440px', margin: '0 auto', width: '100%' }}>
          <div className="hero-dashboard" style={{ margin: 0, width: '100%' }}>
            <img src="/images/ChatGPT_Image_Jun_16_2026_at_04_10_16_PM.webp" alt="Hero Background" style={{ width: '100%', display: 'block' }} />
            <div className="dashboard-overlay-wrapper">
              <HeroDashboardMockup />
            </div>
          </div>
        </div>
      </section>
      <StatsStrip />
      <FeatureShowcase />
      <div className="theme-wrapper" data-theme="light">
        <BenefitsSection />
      </div>
      <BenchmarksSection />
      <UseCasesSection />
      <HowItWorksSection />
      <FaqSection />
    </Layout>
  );
}
