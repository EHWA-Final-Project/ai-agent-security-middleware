# Explained demo publication preparation — 2026-12-18

The user approved the 21-second external Korean narration sample and requested four versions, followed by a website update.

## Ready locally

- Full captioned film: `presentation-ui/public/media/GuardOn_Full.mp4`, 422.234 seconds, 1920×1080.
- Presentation captioned film: `presentation-ui/public/media/GuardOn_Short.mp4`, 165.934 seconds, 1920×1080.
- Resources shows separate captioned/narrated entries and only links files that exist. Both narrated URLs remain null pending production.
- TypeScript and Vite Pages build passed; existing UI tests: 21 passed.
- Chrome desktop and 390px mobile checks passed: four cards, two playable files, correct durations, no page errors or horizontal overflow.
- No engine, research data, or Dashboard source changes. No new model or evaluation runs.

## Publication blocker

The approved external voice exists only as a 21-second MP3. AI Voice Generator is installed but its `create_audio` tool is not exposed in this Codex session. Previous Windows Heami narration is not the approved voice and must not be published as the requested new narration.

Full and presentation scripts, including generation instructions, are prepared in the Desktop delivery folder `GuardOn_Explained_Demo/Natural_Narration`. Receive both complete MP3/WAV files, align chapters and subtitles without accelerating speech, render the two narrated films, verify playback and durations, and fill in their URLs in `src/portal/films.ts`.

The user authorized the site update after all four films are finished. This preparation has not been merged or publicly deployed. Once narration is complete, update and validate all four files, merge to dev and verify the Pages deployment. Existing media URLs remain compatible.
