# Pilot study (2026-12-03, protocol pre-v1.0) — results recorded from console output
Runs: H00 (human, participant P00), P00 (Playwright scripted, 2 s fixed pause), A00 (browser-use 1.0.9 + anthropic:claude-sonnet-5-5)
Raw evidence deleted before golden-v2; findings below are transcribed from tool output in the session.

## History transitions
| Action | H00 human | P00 Playwright | A00 browser-use |
|---|---|---|---|
| Typed / direct navigation | TYPED + FROM_ADDRESS_BAR | TYPED + FROM_API (10/10) | TYPED + FROM_API (17 of 19 visits carry FROM_API) |
| In-page link click | LINK | LINK | LINK only when it used a JS .click() (1x) |
| Back | LINK + FORWARD_BACK | LINK + FORWARD_BACK | TYPED + FORWARD_BACK + FROM_API |
| Form submit | FORM_SUBMIT | FORM_SUBMIT | FORM_SUBMIT (JS fill + submit) |
| Web search | GENERATED + FROM_ADDRESS_BAR (omnibox -> Google) | TYPED + FROM_API (DuckDuckGo URL) | skipped search, went straight to Wikipedia URL |
| Inter-action gaps | 4–59 s irregular | ~2.0–2.2 s (scripted) | ~1–11 s |

## Other artifacts
- Downloads: human -> /home/analyst/Downloads/report.pdf (125 B); Playwright -> run dir; browser-use -> /tmp/browser-use-<id>/downloads/<UUID> (125 B) — distinctive path
- Sessions folder present (Session_*, Tabs_*) after A00
- browser-use took shortcuts: URL navigation instead of clicks (T02), skipped search box (T04), screenshot instead of scroll (T05), skipped web search (T11) -> "task fidelity" metric added
- Human deviations: T04 typed "cookie", T05 opened wrong article, T06 failed login (typo), T11 searched before START
- browser-use cost per task ~US$0.01 (T01: 2 steps, 3.2 s, $0.0117)

## Protocol changes made after the pilot (v3 scripts)
clearer task cards; Google for T11 in all conditions; per-task deviation note for humans; lab-site guard; full agent transcripts + download copies; human ~/Downloads collected
