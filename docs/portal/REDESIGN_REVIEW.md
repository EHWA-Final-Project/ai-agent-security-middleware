# Portal redesign review

Review branch: `presentation/portal-redesign`, based on dev `0ce5eeb4e22e7915790784f70fee7512cc78bb28`.
This is a local design preview, not a deployed change.

## Design

Light sage surfaces, large Korean headings, clearer spacing and a dark interactive execution-record panel. References reviewed: [Linear](https://linear.app), [Vercel](https://vercel.com), [Snyk](https://snyk.io). Their use of clear hierarchy and product surfaces informed the layout; no third-party artwork was copied.

The home preview reads existing condition C records for normal reading, unauthorized email and dangerous output. It preserves the distinction between verdict, SDK call, execution and delivery. Recorded mode and the local execution guide remain explicit. Research numbers and their limitations are unchanged.

Portal-only styles also refine Playground, guides, architecture, research and resources. A collapsible mobile menu replaces the narrow horizontal navigation. Dashboard source, shared styles, public data, Python engine and video assets are unchanged.

## Validation

- TypeScript and Vite Pages build passed.
- Existing Vitest suite: 21 passed, 2 files.
- Chrome acceptance: 10 checks passed; no page errors or failed local requests.
- Five scenarios and their available A/B/C/D conditions checked against raw records.
- Record/replay/pause/reset, Dashboard record links and all five Dashboard screens passed.
- MCP guide clipboard, YAML/Host configuration and Python guide routes passed.
- Both embedded captioned videos and the ZIP link remain present.
- Pages prefix and served JSON match the source.
- All seven portal routes checked at 320px, 390px and 768px: no document overflow.
- Mobile menu open/navigation/close and local-guide navigation passed.
- Desktop and mobile screenshots visually reviewed.

No Python regression suite, live model execution, new model download or external evaluation was run.

## Preview and screenshots

Build with `npm.cmd run build -- --mode pages` in `presentation-ui`, then serve with `npm.cmd run preview -- --port 5178`.

Open <http://127.0.0.1:5178/ai-agent-security-middleware/portal/>.

- [Desktop home](redesign/portal-desktop.png)
- [Mobile home](redesign/portal-mobile-home.png)
- [Playground](redesign/playground-desktop.png)
- [Browser results](redesign/browser-results.json)

The browser acceptance script supports `PLAYWRIGHT_MODULE_PATH`, `CHROME_PATH`, `PORTAL_TEST_URL` and `PORTAL_SCREENSHOT_DIR`; it uses an already installed browser. Public deployment is pending design review.
