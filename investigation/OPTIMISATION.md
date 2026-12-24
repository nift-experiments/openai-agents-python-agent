# Optimisation campaign — round two

Baseline functionality was established first: exact route inventory, content/API extraction from pinned sources, per-locale search, exports and verification. Round two focused on cold/warm/incremental speed, memory clarity, functional parity and a stronger benchmark suite.

## Pipeline optimisation

- **Preparation in-process:** `scripts/build.py` imports preparation functions directly (no phase subprocesses); navigation, route and context state are cached (`nav_stamp`/`nav_order`, prev/next maps, dirty tracking).
- **API extraction:** deterministic alias ordering, used-symbol cross-reference tracking, cached hashes/member metadata and fork-parallel planning/rendering; only affected reference bodies/locale contexts update. Source links and `show_source` supported.
- **Caches/exports:** per-locale search, plaintext/export caches, changed-route maps and Nift skip marker (`generated/state/nift-ok.json` fingerprint + output existence) let no-op builds skip Nift; interrupted builds recover cleanly.
- **Functional parity:** Mermaid 13.0.0 vendored locally and loaded only on pages with diagrams; interactive `(1)!` code annotations; API source links; Steps normalised to one ordered list; accessible focusable code blocks and wrapping for long inline code/links.
- **Agent variant:** compact search arrays, smaller minified CSS/JS (readable source in `assets-src/`), light HTML minification outside code regions.

## Measured results (Linode g6-standard-6, Sydney, sequential)

- Cold clean: **9.71 s** / 105.6 MiB max RSS (sampled cgroup 228 MiB); agent 9.77 s.
- Warm full (3 repeats): **1.86 s median** (1.86, 1.83, 1.87 s) / 23.8 MiB; agent 1.86 s. Upstream MkDocs warm median 236.91 s / 626 MiB (first 257.75 s).
- No-change (3 repeats): **0.26 s median** (0.26, 0.26, 0.27 s); agent 0.26 s.
- One guide edit: median **0.84 s** (1 page); translation **0.83 s** (1 page); repeated 3x each.
- Shared template 1.97 s / CSS 2.06 s (all 1,173 pages); navigation 1.08 s (294 English pages).
- SDK docstring/signature edits: **3.92 / 3.90 s** medians, 16 HTML pages (4 reference routes × 4 locales), ~101 MiB max RSS; add helper 3.87 s, 4 locale pages, route delta 0.
- Modes: modified 0.77 / 0.73 s; hash 0.94 / 0.85 s; hybrid 0.86 / 0.81 s. `hash` is committed for deterministic correctness.
- Relocated cross-machine portability (second Linode, different root): no-op 0.62 s, 0 changed HTML; one-page edit 0.84 s, 1 page; restore 1.53 s.

## Functional parity and browser/accessibility

- Mermaid renders client-side via vendored 13.0.0; interactive annotations expose markers/tooltips and `aria-describedby`; source links present; Steps normalise; long inline code/links wrap; accessible focusable code blocks; ARIA labels, 24px TOC targets and absolute hreflang links.
- Playwright: 0 console errors, 0 request failures, 0 page-width overflow at 1440/768/390 px; 0 axe-core violations on sampled home/guide/API pages; Mermaid SVG and annotation interactions verified.
- Lighthouse (home/guide): 100/100/100/100 / 100/100/100/100 vs upstream 85/90/96/82 / 92/90/96/82.
- nginx wrk home/guide/API: 56656 / 44631 / 33581 req/s vs upstream 31879 / 20006 / 5932.
- Dev `scripts/dev.py`: startup 0.77 s, edit-to-DOM 1.11 s median (3 edits, full-page SSE reload, not HMR). MkDocs `serve`: startup 242.5 s, no DOM update within 45 s while launching a full multilingual rebuild.

## Residual limits

Griffe load/planning and Markdown rendering remain the main API costs; new public symbols can still regenerate reference pages that resolve affected references via the cross-reference index. Sampled aggregate and single-process max RSS are distinct metrics. Agent variant gains are payload/compactness rather than faster render. No Nift core changes were made; all experiments are independent of OpenAI.


## Certification results (10-repetition campaign, 2026-12-24)

Warm full median 2.60 s (2.28–3.48); no-change 0.49 s; guide edit 1.23 s; translation 1.17 s; SDK docstring/signature 4.48/4.36 s. Added output-stat/hash marker recovery, `--verify-outputs`/`--repair-outputs`, list-parsing/table-renderer/docstring/overload/alias fixes, semantic verification, differential and agent-task harnesses. Raw data: `evidence/benchmarks/certification.json` and `evidence/certification/`.

## Editorial certification results (2026-12-24)

Standard 10-run medians: warm full 2.52 s (2.31–2.70); no-change 0.45 s; guide edit 1.26 s; translation 1.22 s; SDK docstring/signature 4.45/4.32 s. Equivalent process-tree RSS 45.4 MiB vs upstream 627.3 MiB. Raw data: `evidence/certification/benchmark-certification.json`.
