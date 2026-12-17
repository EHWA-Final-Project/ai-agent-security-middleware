# UX and dynamic demonstration review

Status: review candidate on `presentation/ux-demo`; **not deployed**. The previously published dev is `05aff0c288e7ce0d1875244deaf675e7ef621e40`. User approval is required before merging into dev; that merge triggers the existing GitHub Pages workflow. No main merge or release tag.

## Changes

- Reuse branding and layout with Home, Architecture, Playground, Integration, Evaluation and Resources navigation. Keep the Dashboard URL and five screens.
- Add implementation-based system, Library/Proxy boundary and cross-layer diagrams. A stdio proxy does not automatically receive the original prompt or full agent context.
- Separate Recorded exploration from local integration. Move SDK calls, server execution and output delivery to the Playground summary; keep unknowns and guard evidence in expandable details.
- Split MCP/Python guides with copyable policy YAML, Host JSON and Library examples. Existing `#connect` and `#research` links remain supported.
- Replace static videos with real screen-recording edits, preserving media URLs. Update PDF screenshots without increasing the 3/7-page counts. Existing QR targets remain unchanged.

## Validation completed

- TypeScript and Vite Pages build: PASS.
- Vitest: 21 tests in 2 files passed.
- Chrome acceptance: eight check groups, including available Recorded conditions vs source JSON, replay, clipboard/configuration, five Dashboard screens and links, seven routes at desktop/390px/768px. See `screenshots/browser-results.json`.
- Both final MP4s played and sought to the midpoint in Chrome; 1920×1080 H.264, 30fps. Full 206.8s; short 74.867s.
- Both served PDFs match their packaged bytes; 3/7 pages and zero content overflow.
- Protected source paths, original public data/graphs and Dashboard implementation have no diff from the dev baseline. No Python regression suite, model download, LLM run or external evaluation was performed.

The local capture terminal executed the existing setup verifier, scripted Library example and Evidence example once each, all exit 0. It streamed a real PowerShell process, with personal paths masked. Capture helpers are not a new public backend. The videos distinguish actual local MCP execution, Scripted Model and historical Recorded results. Completed scenes were retained after two capture-navigation interruptions; commands were not repeated. Raw WebM recordings and exact edit segments are included in the delivery ZIP.

## Review artifacts and limits

Desktop `GuardOn_Presentation_Assets.zip` contains MP4s, SRTs, raw recordings, editing scripts, updated PDF/HTML guides, screenshots, architecture, unchanged graphs/QR, transcript and checksums. Its README and `Text/final-delivery.json` identify the candidate SHA and PR. `Text/candidate-verification.json` is explicitly a local candidate check, not proof of public deployment.

Public portal remains https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/ . Review locally with:

```powershell
npm.cmd --prefix presentation-ui run build -- --mode pages
npm.cmd --prefix presentation-ui run preview -- --port 5178
```

Open `http://127.0.0.1:5178/ai-agent-security-middleware/portal/`. The PDFs and MP4s use their existing `/guides/` and `/media/` paths beneath the Pages base.

Presentation Freeze remains confirmed; Strict Final Release remains NO-GO. Qwen Live timeout, native macOS final verification and independent customer acceptance are not resolved by this presentation work. Mobile checks use Chrome viewports, not physical iPhone/Safari testing. No new experiment values or inferred missing fields were introduced.
