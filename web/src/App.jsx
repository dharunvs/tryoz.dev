import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react';

const pageLoaders = {
  index: () => import('./pages/Index'),
  docs: () => import('./pages/Docs'),
  contact: () => import('./pages/Contact'),
  privacy: () => import('./pages/Policy'),
  terms: () => import('./pages/TermsOfService'),
  playground: () => import('./pages/Playground'),
  notfound: () => import('./pages/NotFound'),
};

const pages = Object.fromEntries(
  Object.entries(pageLoaders).map(([key, loader]) => [key, lazy(loader)]),
);

const pagesByPath = {
  '/': 'index',
  '/index.html': 'index',
  '/docs': 'docs',
  '/docs.html': 'docs',
  '/contact': 'contact',
  '/contact.html': 'contact',
  '/privacy-policy': 'privacy',
  '/privacy-policy.html': 'privacy',
  '/terms-of-service': 'terms',
  '/terms-of-service.html': 'terms',
  '/playground': 'playground',
};

const transitionTimings = {
  enter: 360,
  hold: 120,
  exit: 460,
};

const LANDING_BUILD_ID = 'landing-2026-07-10-cache-bust-1';

function normalizePathname(pathname) {
  if (!pathname) return '/';
  const normalized = pathname.replace(/\/+$/, '');
  return normalized || '/';
}

function getPageFromPathname(pathname) {
  const normalized = normalizePathname(pathname);
  if (pagesByPath[normalized]) return pagesByPath[normalized];
  if (/^\/docs\/[^/.]+$/.test(normalized)) return 'docs';
  return null;
}

function getPageContext() {
  const pageFromPath = getPageFromPathname(window.location.pathname);
  return pageFromPath || 'notfound';
}

function getUrlPath(url) {
  return `${url.pathname}${url.search}${url.hash}`;
}

function getDecodedHash(url) {
  const hash = url.hash.replace('#', '');
  if (!hash) return '';

  try {
    return decodeURIComponent(hash);
  } catch {
    return hash;
  }
}

function getBlackoutTarget(url) {
  return getPageFromPathname(url.pathname);
}

function shouldUseBlackoutTransition(currentTarget, nextTarget) {
  return Boolean(currentTarget && nextTarget && currentTarget !== nextTarget);
}

function scrollToUrlTarget(url) {
  const hash = getDecodedHash(url);

  if (!hash) {
    window.scrollTo({ top: 0, left: 0, behavior: 'auto' });
    return;
  }

  const target = document.getElementById(hash);
  if (!target) {
    window.scrollTo({ top: 0, left: 0, behavior: 'auto' });
    return;
  }

  const headerHeight = document.querySelector('.site-header')?.getBoundingClientRect().height ?? 0;
  const targetTop = target.getBoundingClientRect().top + window.scrollY - headerHeight;
  window.scrollTo({ top: Math.max(0, targetTop), left: 0, behavior: 'auto' });
}

export default function App() {
  const [page, setPage] = useState(getPageContext);
  const [transitionState, setTransitionState] = useState('idle');
  const timersRef = useRef(new Set());
  const transitionInFlightRef = useRef(false);
  const blackoutTargetRef = useRef(getBlackoutTarget(new URL(window.location.href)));

  const wait = useCallback((duration) => {
    return new Promise((resolve) => {
      const timeoutId = window.setTimeout(() => {
        timersRef.current.delete(timeoutId);
        resolve();
      }, duration);

      timersRef.current.add(timeoutId);
    });
  }, []);

  const clearTimers = useCallback(() => {
    timersRef.current.forEach((timeoutId) => window.clearTimeout(timeoutId));
    timersRef.current.clear();
  }, []);

  const scheduleScrollToUrlTarget = useCallback((nextUrl) => {
    const scrollToTarget = () => scrollToUrlTarget(nextUrl);

    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(scrollToTarget);
    });

    [80, 180, 360, 620].forEach((delay) => {
      const timeoutId = window.setTimeout(() => {
        timersRef.current.delete(timeoutId);
        scrollToTarget();
      }, delay);

      timersRef.current.add(timeoutId);
    });
  }, []);

  const finishNavigation = useCallback((nextUrl, nextPage, mode = 'push') => {
    const nextPath = getUrlPath(nextUrl);

    if (mode === 'push') {
      window.history.pushState({}, '', nextPath);
    } else if (mode === 'replace') {
      window.history.replaceState({}, '', nextPath);
    }

    document.body.dataset.page = nextPage;
    blackoutTargetRef.current = getBlackoutTarget(nextUrl);
    setPage(nextPage);
    scheduleScrollToUrlTarget(nextUrl);
  }, [scheduleScrollToUrlTarget]);

  const navigateWithoutBlackout = useCallback(
    async (nextUrl, nextPage, mode = 'push') => {
      if (transitionInFlightRef.current) return;

      transitionInFlightRef.current = true;
      try {
        await pageLoaders[nextPage]?.();
        finishNavigation(nextUrl, nextPage, mode);
      } finally {
        transitionInFlightRef.current = false;
      }
    },
    [finishNavigation],
  );

  const startRouteTransition = useCallback(
    async (nextUrl, mode = 'push') => {
      const nextPage = getPageFromPathname(nextUrl.pathname);
      const currentTarget = blackoutTargetRef.current ?? getBlackoutTarget(new URL(window.location.href));
      const nextTarget = getBlackoutTarget(nextUrl);
      if (!nextPage || transitionInFlightRef.current || !shouldUseBlackoutTransition(currentTarget, nextTarget)) return;

      const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      transitionInFlightRef.current = true;

      if (prefersReducedMotion) {
        finishNavigation(nextUrl, nextPage, mode);
        transitionInFlightRef.current = false;
        return;
      }

      clearTimers();
      setTransitionState('entering');

      await Promise.all([
        wait(transitionTimings.enter),
        pageLoaders[nextPage]?.(),
      ]);

      finishNavigation(nextUrl, nextPage, mode);
      setTransitionState('covered');

      await wait(transitionTimings.hold);
      setTransitionState('exiting');

      await wait(transitionTimings.exit);
      setTransitionState('idle');
      transitionInFlightRef.current = false;
    },
    [clearTimers, finishNavigation, wait],
  );

  useEffect(() => {
    document.documentElement.dataset.landingBuild = LANDING_BUILD_ID;

    const titles = {
      index: 'Oz — MCP Docs for Agents',
      docs: 'Docs — Oz',
      contact: 'Contact — Oz',
      privacy: 'Privacy Policy — Oz',
      terms: 'Terms of Service — Oz',
      playground: 'Playground — Oz',
      notfound: 'Page not found — Oz',
    };

    document.title = titles[page] ?? titles.index;
  }, [page]);

  useEffect(() => {
    if ('scrollRestoration' in window.history) {
      window.history.scrollRestoration = 'manual';
    }
  }, []);

  useEffect(() => {
    const handleDocumentClick = (event) => {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      ) {
        return;
      }

      const link = event.target.closest('a[href]');
      if (!link || link.target || link.hasAttribute('download')) return;

      const nextUrl = new URL(link.href, window.location.href);
      if (nextUrl.origin !== window.location.origin) return;

      const nextPage = getPageFromPathname(nextUrl.pathname);
      if (!nextPage) return;

      const currentTarget = blackoutTargetRef.current ?? getBlackoutTarget(new URL(window.location.href));
      const nextTarget = getBlackoutTarget(nextUrl);
      const currentPath = normalizePathname(window.location.pathname);
      const nextPath = normalizePathname(nextUrl.pathname);
      const isSameDocument =
        currentPath === nextPath &&
        window.location.search === nextUrl.search;
      const shouldBlackout = shouldUseBlackoutTransition(currentTarget, nextTarget);

      if (isSameDocument && !shouldBlackout) return;

      event.preventDefault();

      if (shouldBlackout) {
        startRouteTransition(nextUrl);
        return;
      }

      navigateWithoutBlackout(nextUrl, nextPage);
    };

    const handlePopState = () => {
      const nextUrl = new URL(window.location.href);
      const nextPage = getPageFromPathname(nextUrl.pathname);

      if (!nextPage) return;

      const currentTarget = blackoutTargetRef.current;
      const nextTarget = getBlackoutTarget(nextUrl);
      if (nextPage === page && currentTarget === nextTarget) return;

      if (!shouldUseBlackoutTransition(currentTarget, nextTarget)) {
        navigateWithoutBlackout(nextUrl, nextPage, 'none');
        return;
      }

      startRouteTransition(nextUrl, 'none');
    };

    document.addEventListener('click', handleDocumentClick);
    window.addEventListener('popstate', handlePopState);

    return () => {
      document.removeEventListener('click', handleDocumentClick);
      window.removeEventListener('popstate', handlePopState);
    };
  }, [navigateWithoutBlackout, page, startRouteTransition]);

  useEffect(() => {
    const updateBlackoutTarget = () => {
      blackoutTargetRef.current = getBlackoutTarget(new URL(window.location.href));
    };

    window.addEventListener('hashchange', updateBlackoutTarget);
    return () => {
      window.removeEventListener('hashchange', updateBlackoutTarget);
    };
  }, []);

  useEffect(() => {
    document.body.dataset.page = page;
  }, [page]);

  useEffect(() => {
    return () => {
      clearTimers();
    };
  }, [clearTimers]);

  const Page = pages[page] ?? pages.index;

  return (
    <>
      <Suspense fallback={null}>
        <Page key={page} />
      </Suspense>
      <div className={`route-transition route-transition-${transitionState}`} aria-hidden="true" />
    </>
  );
}
