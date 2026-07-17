# Frontend — Formula Assistant

Vite + React 19 in **plain JavaScript (JSX)** — no TypeScript. Tailwind v4, shadcn/ui-style
components, reactbits-style motion, and react-markdown + KaTeX for rendering formulas.

## Run

```bash
npm run dev      # http://localhost:5173 (proxies /api → :8000)
npm run build    # production build to dist/
npm run lint
```

The backend must be running on port 8000 (see `../backend`). In dev the app talks to the
backend **directly** at `http://localhost:8000/api` (CORS-enabled) rather than through the
Vite proxy — the dev proxy buffers Server-Sent Events, which would stall token streaming.
Production builds use same-origin `/api`. Override the base URL with `VITE_API_BASE` if needed.

## Structure

- `src/lib/api.js` — REST + SSE streaming client.
- `src/hooks/useChat.js` — chat state machine (send / stream / stop / clear).
- `src/hooks/useTheme.js` — light/dark toggle.
- `src/components/ui/` — shadcn-style primitives (button, input, card, badge, textarea).
- `src/components/chat/` — message list, bubbles, markdown/KaTeX, sources, composer, empty state.
- `src/components/layout/` — header, sidebar, documents (upload) panel.
- `src/components/reactbits/` — animated gradient text + fade-in wrapper.

Path alias `@/` → `src/` (see `jsconfig.json` + `vite.config.js`).
