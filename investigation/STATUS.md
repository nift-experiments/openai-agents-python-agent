# STATUS.md — openai-agents-python-agent

## Phases

| Phase | Status | Evidence |
|---|---|---|
| 1 Baseline frozen | done | `investigation/BASELINE.md`, `baseline/routes.txt`, `evidence/baseline/` |
| 2 Parity contract + verification | done | `investigation/PARITY-CONTRACT.md`, `scripts/verify.py`, `investigation/verification-report.json` |
| 3 Nift structure + compatibility | done | `scripts/prepare.py`, `scripts/build.py`, `.nift/config.json` |
| 4 Shared shells/templates/assets | done | `templates/page.html`, `public/assets/`, `assets-src/` (agents) |
| 5 Authored content preserved | done | `upstream/`; no source rewrites |
| 6 Functional/source parity | done | component adapter/TypeDoc (TS) or Griffe/Markdown/Mermaid/annotations/source links (Python) |
| 7 Route/content/structure/browser verification | done | `scripts/verify.py` (0 issues), Playwright/axe/Lighthouse evidence |
| 8 Incremental correctness + repeats | done | `scripts/benchmark.py`, `evidence/benchmarks/nift-v420.json` |
| 9 Optimisation/parity campaign | done | `investigation/OPTIMISATION.md`, `evidence/benchmarks/round2-suite.json` |
| 10 Reports/publication | done | README, lab report, investigation documents, evidence, committed |

## Current state — round two

- Exact routes: 1,173 HTML pages; verification passed with 0 issues, 0 axe-core violations on sampled browser pages, 0 console errors/overflow.
- Cold clean: 9.71 s / 105.6 MiB max RSS; warm full median 1.86 s / 23.8 MiB; no-change median 0.26 s (three repeats each). Upstream warm median 236.91 s / 626 MiB.
- Incremental medians: guide 0.84 s, translation 0.83 s, template 1.97 s, CSS 2.06 s, navigation 1.08 s, API docstring 3.92 s, signature 3.90 s, add public export 3.87 s.
- Dev loop: `scripts/dev.py` starts 0.77 s, edit-to-DOM 1.11 s median (full-page live reload, not HMR). nginx wrk home 56656 req/s vs upstream 31879; Lighthouse home/guide 100/100/100/100/100/100/100/100.
- Relocated cross-machine no-op: 0.62 s, 0 changed HTML; res recommended mode `hash` committed.
- Known divergences and limitations: `investigation/KNOWN-DIVERGENCES.md`.
