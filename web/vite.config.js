import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The site is a single-page app: App.jsx picks the page from the URL path.
// FastAPI serves dist/index.html for every page route in production; in
// development, API and MCP calls are proxied to the backend on :8000.
const backend = 'http://localhost:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/search': backend,
      '/libraries': backend,
      '/mcp': backend,
      '/api': backend,
      '/playground': backend,
    },
  },
  build: { outDir: 'dist', emptyOutDir: true },
});
