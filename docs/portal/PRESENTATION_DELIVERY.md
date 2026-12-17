# Final presentation deliverables

The owner approved PR58 and final media/guide publication on the existing GitHub Pages site. PR58 merged as `8ddae7215bece36bb5099d21b7419888e3cf1169`; the portal deployment succeeded. This follow-up publishes only finished presentation media and PDF links, not new product functionality.

## Published files

- `/media/GuardOn_Full.mp4`: 216 seconds, 1920×1080, 30fps, H.264/yuv420p, 2,359,952 bytes.
- `/media/GuardOn_Short.mp4`: 70 seconds, same format, 832,335 bytes.
- `/guides/GuardOn_Visitor_Quick_Start.pdf`: Korean, 3 pages.
- `/guides/GuardOn_Integration_Guide.pdf`: Korean, 7 pages.

Videos use real browser captures and sanitized real execution-result captures with Korean captions, highlighted evidence and separate mode labels. They are caption-led static editorial videos, not recordings of current Qwen Live inference. Both reuse the same source captures; there is no audio track. Full+short total about 3.2 MB, so the existing Pages artifact can serve them without a new paid service, account, release tag or large-video hosting dependency. Only final MP4/PDF files are committed; editing sources, original screenshots, frames, QR files and the ZIP are delivered separately in `GuardOn_Presentation_Assets`.

## Evidence and minimum verification

Current code is the frozen security engine. The only fresh backend work was running the existing customer setup (5 explicit requests), Scripted Library, and Evidence examples once for capture. All exited 0; the new Evidence SQLite read-only integrity check returned `ok`.

Modes remain separate:

1. Current real local MCP calls with explicit synthetic requests: normal read ALLOW / SDK1; out-of-scope, traversal and simulated email BLOCK / SDK0.
2. Current Scripted Model + real MCP: executed=true, delivered=true; not Qwen inference.
3. Historical actual Qwen3:8b Recorded results and unchanged research graphs.
4. Historical external ollmcp Host explicit Tool requests; not rerun and not model inference.
5. Web Recorded Playground; no new Tool execution or inference.

No full Python regression, model execution/download, external benchmark, A/B/C/D reevaluation, engine or research-data change. Current Qwen Live remains incomplete; Strict Final Release remains NO-GO. Presentation Freeze status is preserved.

FFprobe verified codec, dimensions, frame rate and duration for both final files; first/middle/last frames were decoded from MP4. Chrome PDF output verified 3/7 pages and no content overflow. Public URLs, browser playback and QR decoding are checked at delivery. All QR PNG/SVG targets are real publicly reachable URLs; the video QR is made only after the video responds successfully.

Original portal README and PR58 describe the earlier pre-publication review state. This document records the subsequent owner-approved publication, not a change to historical QA outcomes.
