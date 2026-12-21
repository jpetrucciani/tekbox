import { defineConfig } from 'vitepress';

const base = process.env.VITEPRESS_BASE ?? '/';

export default defineConfig({
  lang: 'en-US',
  title: 'tekbox',
  description:
    '130-applet static Unix toolkit & injectable POSIX shell written in Tektite (.tek)',
  base,
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}tekbox.svg` }],
    ['meta', { property: 'og:title', content: 'tekbox — 130-Applet Static Unix Toolkit' }],
    [
      'meta',
      {
        property: 'og:description',
        content:
          'Single ~5.0 MiB static musl binary with 110/130 pure & hybrid .tek applets, injectable POSIX sh with readline, exact-parity benchmarks, and everystate-verified TLA+ specs.',
      },
    ],
  ],
  themeConfig: {
    logo: '/tekbox.svg',
    nav: [
      { text: 'Home', link: '/' },
      { text: 'Getting Started', link: '/getting-started' },
      { text: 'Applets', link: '/applets' },
      { text: 'Shell', link: '/shell' },
      { text: 'Benchmarks', link: '/BENCHMARKS' },
      { text: 'Verification', link: '/VERIFICATION' },
    ],
    sidebar: [
      {
        text: 'Guide',
        items: [
          { text: 'Getting Started', link: '/getting-started' },
          { text: 'Injectable POSIX Shell', link: '/shell' },
          { text: 'Development & Verification', link: '/development' },
        ],
      },
      {
        text: 'Reference & Quality',
        items: [
          { text: 'All 130 Applets', link: '/applets' },
          { text: 'Benchmarks', link: '/BENCHMARKS' },
          { text: 'Formal Verification (TLA+)', link: '/VERIFICATION' },
        ],
      },
    ],
    socialLinks: [{ icon: 'github', link: 'https://github.com/jpetrucciani/tekbox' }],
    search: {
      provider: 'local',
    },
    editLink: {
      pattern: 'https://github.com/jpetrucciani/tekbox/edit/main/docs/:path',
      text: 'Edit this page on GitHub',
    },
  },
  markdown: {
    config: (md) => {
      // Rewrite relative `../<repo-file>` links (used in docs/*.md on GitHub) to GitHub blob URLs
      const defaultRender =
        md.renderer.rules.link_open ||
        ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options));
      md.renderer.rules.link_open = (tokens, idx, options, env, self) => {
        const hrefIdx = tokens[idx].attrIndex('href');
        if (hrefIdx >= 0) {
          const href = tokens[idx].attrs?.[hrefIdx]?.[1];
          if (href && href.startsWith('../')) {
            const rel = href.replace(/^\.\.\//, '');
            const kind = rel.endsWith('/') ? 'tree' : 'blob';
            tokens[idx].attrs![hrefIdx][1] =
              `https://github.com/jpetrucciani/tekbox/${kind}/main/${rel}`;
          }
        }
        return defaultRender(tokens, idx, options, env, self);
      };
    },
  },
  cleanUrls: true,
  sitemap: {
    hostname: `${(process.env.VITEPRESS_SITE_URL ?? 'https://tekbox.gemologic.dev').replace(/\/+$/, '')}/`,
    lastmodDateOnly: false,
  },
});
