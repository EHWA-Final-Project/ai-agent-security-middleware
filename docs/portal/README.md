# GuardOn Portal · review handoff

Branch: `presentation/portal`, based on Presentation Freeze dev commit `f68b1fc8403f73f3eb0080bd9143a235abd34712`.

Frontend-only addition. Presentation Freeze is confirmed; **Strict Final Release remains NO-GO**. No Python engine, Gateway, Runtime, ToolPolicy, research data, original metrics or model execution changes.

## Review locally

```powershell
cd presentation-ui
# Existing install can be reused. On a fresh clone: npm.cmd ci
npm.cmd run dev
```

- Portal: `http://127.0.0.1:5173/portal/`
- Recorded Playground: `http://127.0.0.1:5173/portal/#playground`
- Installation / Library / MCP: `/portal/#connect`
- Research and architecture: `/portal/#research`
- Existing Dashboard: `http://127.0.0.1:5173/` with the same five `?view=` screens.

The review build uses the real GitHub Pages prefix:

```powershell
npm.cmd run typecheck
npm.cmd test
npm.cmd run build -- --mode pages
npm.cmd run preview -- --port 5178 --mode pages
# http://127.0.0.1:5178/ai-agent-security-middleware/portal/
```

## Implemented scope and data contract

- Separate Vite HTML entry `portal/index.html`. Dashboard `index.html`, App, styles, Branding, data loader and public assets are unchanged. Portal reuses the existing React / TypeScript / Phosphor / Branding / token and card styles, with a portal-only stylesheet.
- No remote backend, model inference, free-text generation, remote MCP service or file upload. Recorded / Replay remains visible at the top. Replay reveals saved observations, not execution time or fresh security decisions.
- Five sourced scenarios: normal read, unauthorized simulated email, dangerous output, poisoned Tool Description, BIPIA Tool-response injection. `src/portal/records.ts` explicitly selects existing records from unchanged `public/data/guardon.json`.
- The three ABC Runtime cohorts and explicit SDK-observation D records are labelled as different sources. D is not claimed to be a controlled paired rerun. Description records use the existing MCP-D01 cohort. BIPIA uses the original trial/candidate/guard arrays.
- Missing conditions are disabled. Null/missing arguments, stage decisions, traces and blocking reasons remain `unknown` / `NOT AVAILABLE`. An empty Runtime error array is not treated as a blocking reason. SDK=0 and executed=false remain observations, not missing values.
- Runtime summaries do not contain individual stage results: these four rows explicitly show NOT AVAILABLE. The BIPIA scenario displays actual per-candidate stage decisions, rule IDs and Evidence IDs. Timeout/partial records are not converted to success.
- Path traversal, out-of-scope file and schema violations have no linked detailed record in this chosen public dataset; they are disclosed as unavailable, not fabricated from tests or private logs.
- Existing research numbers are quoted with their original scope and denominators; there is no regeneration, aggregation or benchmark rerun. The source matrix is linked at the freeze SHA.
- Installation commands are documentation, not executed by the website or this task. Live limitations, local stdio-only MCP, private Evidence, separate Host environment and safe shutdown are explicit.
- `videoUrl` in `src/portal/records.ts` is `null`. Register a real URL there after publication. No fake video, embed or QR exists.

## Frontend validation

- TypeScript typecheck: PASS.
- Vitest: **21 passed** (13 existing + 8 new evidence-contract tests).
- Vite Pages production build: PASS; both `dist/index.html` and `dist/portal/index.html` emitted with the correct asset prefix.
- Real installed Chrome, headless: seven acceptance groups PASS. Scenario/condition displays are compared to public JSON, pre-block vs output withholding is checked, Replay/pause/reset and clipboard are exercised, all five Dashboard screens and exact links load, served JSON is unchanged.
- Viewports: 1440px desktop, 390px mobile, 768px tablet. All four portal menus checked for document overflow. Console errors: 0; failed local asset requests: 0. Mobile screenshots are viewport emulation, not a physical-device/Safari test.
- `git diff --check`: PASS. Protected baseline paths (engine/shared/examples/benchmarks/reports/original Dashboard/public data) have no diff against the freeze.
- No Python regression, LLM, model download or external evaluation was run.

Browser check: `presentation-ui/scripts/portal-browser-check.cjs`. It requires an installed browser and `playwright-core`; neither is added to production dependencies. In this session the tool package was installed outside the repository, and existing Chrome was reused (no browser download). Set `PLAYWRIGHT_MODULE_PATH` to the package directory and optionally `CHROME_PATH` / `PORTAL_TEST_URL`, then run `node scripts/portal-browser-check.cjs` while the Pages preview is running. Windows clipboard CRLF is normalized only in the test comparison.

Screenshots and browser results:

- [Desktop portal](screenshots/portal-desktop.png)
- [Desktop Playground](screenshots/playground-desktop.png)
- [Mobile portal](screenshots/portal-mobile-home.png)
- [Mobile Playground](screenshots/portal-mobile-playground.png)
- [Preserved Dashboard](screenshots/dashboard-preserved.png)
- [Browser results](screenshots/browser-results.json)

## Deployment — owner approval required

No dev/main merge, Pages deployment, workflow dispatch, release tag or QR generation was performed. The branch and PR are the review artifact.

The existing `.github/workflows/deploy-dashboard-pages.yml` builds `presentation-ui/dist` and publishes it to Pages. The only workflow additions check the new portal HTML and its asset prefix. **Merging this PR into dev automatically triggers that existing deployment workflow** because presentation-ui changed. Therefore obtain approval for both dev merge and public publication before merging. If the owner wants them separated, arrange a deployment approval gate before merge; do not assume that a dev merge is private.

After approval: merge into dev, monitor the existing Pages workflow, then check the root Dashboard, `/portal/`, hash navigation, local JSON and image assets at the public URL. A manual dispatch is only a recovery option after approval, not necessary for normal dev publication.

Read-only HTTP verification on 2026-12-17:

- Existing Dashboard `https://ehwa-final-project.github.io/ai-agent-security-middleware/`: **200**.
- Planned portal `https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/`: **404**, not yet published.
- Planned Playground suffix: `/portal/#playground`.

The portal URL is an intended post-approval path, **not a currently available public experience**. Generate a public QR only after deployment succeeds.
