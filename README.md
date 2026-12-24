# openai-agents-python — performance-oriented agent-maintained Nift migration (Nift Labs experiment)

**Independent experiment.** This repository is not affiliated with, authorised by, or endorsed by OpenAI. It migrates the public documentation repository `https://github.com/openai/openai-agents-python` at commit `14970b205abd4c1871aa3cee77fc1fe2c87293a9` to Nift **v4.20.0** for evaluation. The official documentation lives at https://openai.github.io/openai-agents-python/.

Sibling implementation: [`nift-experiments/openai-agents-python`](https://github.com/nift-experiments/openai-agents-python).

## What this is

A performance-oriented agent-maintained documentation publication for the OpenAI Agents SDK (Python) replacing MkDocs Material as the site generator while preserving the upstream authored sources, route structure, multilingual content and generated API reference.

- **Pinned upstream:** `https://github.com/openai/openai-agents-python` @ `14970b205abd4c1871aa3cee77fc1fe2c87293a9` (MIT licence, Copyright © 2025 OpenAI; `LICENSE` and `upstream/LICENSE` preserved).
- **Pinned generator:** official Nift v4.20.0 Linux binary, SHA-256 `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31`.
- **API tooling:** Griffe 2.5.0 direct API inspection; Python-Markdown 3.10.2 + pymdown-extensions 12.1 + Pygments 2.21.1.
- **No upstream HTML is consumed.** Both API extraction and content preparation run from the pinned source snapshot in `upstream/`.

## Route inventory

| Route family | en | ja | ko | zh | Total |
|---|---:|---:|---:|---:|---:|
| API reference | 252 | 252 | 252 | 252 | 1,008 |
| Guides (including home) | 41 | 41 | 41 | 41 | 164 |
| 404 (English only) | 1 | 0 | 0 | 0 | 1 |
| **Total** | **294** | **293** | **293** | **293** | **1,173** |

The route set matches the upstream production output exactly (verified against `baseline/routes.txt`). API reference content is published under each locale prefix as in the upstream fallback behaviour; UI chrome, navigation, TOC and metadata are localized while localized authored guides retain their committed translations.

## Architecture

- **Agent source model:** the same pinned sources rendered to lightly minified static HTML bodies with compact search arrays, a smaller original stylesheet and a minified vanilla controller. Shared templates hold all page chrome. The final implementation keeps inline minified bodies after a shared-body-file prototype proved slower (see `investigation/OPTIMISATION.md`).
- **API extraction:** `scripts/extract_api.py` loads the pinned SDK with Griffe directly (the structured inspection layer beneath mkdocstrings), builds a 10k+ symbol cross-reference index including aliases and inherited members, and renders reference pages incrementally. Griffe is only invoked when SDK source or reference stubs change; pages are regenerated when their dependency source files, stub text or cross-reference index changed. No MkDocs or mkdocstrings page HTML is consumed.
Griffe resolves modules, classes, functions, attributes, type aliases, decorated/async functions, generics, re-exports, inheritance and docstring sections. Signatures, annotations and docstrings are rendered as HTML with canonical heading identifiers (`agents.module.Class.member`).

- **Preparation:** `scripts/prepare.py` hashes source files and extracts/changes only affected pages, writes compact JSON contexts under `generated/data/routes/`, a Nift tracked registry (`.nift/tracked.json`), localized navigation (`generated/site/nav/`), search records and route metadata. Incremental state lives in `generated/state/manifest.json`.
- **Nift rendering:** one shared template (`templates/page.html`) composes canonical metadata, alternates, responsive sidebar, TOC, previous/next links, language switcher, dark/light mode and accessible search dialog. Nift owns HTML generation, incremental dependency tracking and publication. `content/` is optional (`optional-content: true`) and templates read injected page contexts. The `pre build` hook (`scripts/prepare.f`) refreshes preparation on ordinary `nift build`; `scripts/build.py` runs the measured staged pipeline.
- **API reference:** Griffe traverses the pinned package, renders classes, functions, dataclasses, generics, overloads, async functions, re-exports and inherited members into HTML pages, and resolves `[label][agents.symbol]` cross-references in guides and docstrings. All 252 reference pages per locale (1,008 routes) are present.
- **Multilingual:** locales `en`, `ja`, `ko`, `zh`. One localized document edit rebuilds only that locale page. A shared navigation label edit rebuilt only the English locale pages in the measured test (294 pages). Translation heading content and aliases are preserved; three translated sandbox-guide heading-ID sequence warnings and one historical English `concepts_1` exception are disclosed in `KNOWN-DIVERGENCES.md`.
- **Search and exports:** static per-locale JSON search indexes (`public/search/<locale>.json`) are loaded lazily by a dependency-free vanilla controller; `sitemap.xml`, `llms.txt` and `llms-full.txt` are generated from published routes/content. CSS/JS are original to this experiment (no Starlight/Material CSS or JS), with no remote runtime requests.
- **Assets:** upstream documentation images are copied from `upstream/docs/assets/images` under their MIT licence; OpenAI logos/wordmarks are not reproduced. `stylesheets`, templates and controller are original.

## Reproduce

Requirements: Nift v4.20.0 on `PATH` (or `NIFT_BIN`), Python 3.11+; for TypeScript also Node.js 24 and npm. Run all commands from this repository root.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Full clean production-equivalent build (extraction + preparation + Nift + search + exports)
.venv/bin/python scripts/build.py --cold

# Warm rebuild / incremental rebuild
.venv/bin/python scripts/build.py --full
.venv/bin/python scripts/build.py

# Direct Nift incremental build (the pre-build hook runs preparation)
NIFT_SKIP_PREPARE=0 nift build

# Functional verification (route parity, metadata, headings, links/anchors, API, search, exports)
.venv/bin/python scripts/verify.py

# Reproduce warm/incremental/mode benchmarks (temporarily edits and restores inputs; ten repetitions)
.venv/bin/python scripts/dev.py                # dev server + automatic live reload (not HMR)
.venv/bin/python scripts/benchmark.py --repeats 10
```

After an interrupted build, run `nift build --repair` once and repeat the build. Outputs are written to `public/`; serve the experimental base path `/openai-agents-python/` with a local static server/proxy that strips that prefix (for example nginx `location /openai-agents-python/ { alias /path/to/public/; }`).

## Measured results (certification, 2026-12-24)

Hosts: two isolated shared-CPU Linode `g6-standard-6` instances (6 shared vCPU, 16 GiB RAM, 320 GB SSD, Sydney). Publication benchmarks ran sequentially on the primary host; serving/browser/search/portability ran on an equivalent secondary host. Dedicated-CPU plans were denied by account entitlement; no dedicated-CPU claim is made. Raw JSON/logs and individual observations are in `evidence/benchmarks/certification.json` and `evidence/certification/`.

| Headline result | Certified value |
|---|---:|
| Upstream warm full publication (10-run median) | 261.61 s (252.77–270.51) |
| Nift faithful warm full publication (10-run median) | **2.52 s** (2.31–2.70) |
| Publication speedup (faithful vs upstream) | **103.8×** |
| Routes published | 1,173 (agent variant 2.60 s warm full) |
| Nift incremental no-change | 0.45 s median (10) |
| Nift one-guide edit / translation edit | 1.26 s / 1.22 s median (10) |
| Measured warm repetitions | 10 per configuration |

Median is the arithmetic mean of the two middle observations for n=10; ranges are min–max; no confidence intervals are claimed. Cold complete is a separate workload: Nift 10.52 s (93.5 MiB GNU-time / 612.8 MiB process-tree / 196.0 MiB cgroup delta). Upstream cold was not re-timed in the final 10-run capture; round-two wall reference 257.75 s. Warm timings exclude dependency installation, verification and semantic analysis; no end-to-end CI runner timing or HMR comparison is claimed. `scripts/dev.py` is full-page live reload, not HMR.

| Additional workload | Upstream | Nift faithful | Nift agent |
|---|---:|---:|---:|
| Warm full (10, median) | 261.61 s (252.77–270.51) | 2.52 s (2.31–2.70) | 2.60 s (2.28–3.48) |
| No-change (10, median) | not supported | 0.45 s | 0.48 s |
| Guide edit (10, median) | full build | 1.26 s (1.12–1.70) | 1.23 s (1.15–1.37) |
| Translation edit (10, median) | full build | 1.22 s (1.13–1.66) | 1.17 s (1.11–1.36) |
| SDK docstring / signature (10, median) | full rebuild | 4.45 / 4.32 s | 4.43 / 4.36 s |
| Warm full process-tree RSS (10, median) | 627.3 MiB | 45.4 MiB (13.8× lower) | 45.2 MiB |
| Warm full cgroup delta (10, median) | 609.7 MiB | 27.4 MiB (22.2× lower) | 27.3 MiB |
| Warm full GNU-time max RSS (single process) | not measured in final run | 27.2 MiB | 27.3 MiB |

Equivalent memory comparisons use sampled process-tree RSS (primary) and sampled cgroup peak delta (cross-check) for both implementations. GNU-time maximum RSS is a single-process Nift metric and was not captured for upstream's final warm runs, so it is not used for a ratio. Browser JavaScript heap is a client measurement, not build memory.

### Verification summary

- Routes: **1,173** published / 1,173 expected (missing 0, extra 0).
- Structure/metadata: 1,173 pages checked; issues: {}.
- URL contract: canonical checked 1,173; hreflang tags 3,516; canonical mismatches 0; missing hreflang 0; nonreciprocal 0; sitemap 1,172/1,172 (missing 0, extra 0); 404 present True.
- Links: 1,173 pages; **total occurrences 212,248** = local internal 175,027 + same-origin absolute 4,689 + fragment-only 18,017 + external inventoried 14,515 (not fetched); unique local destinations 2,548; anchor occurrences 20,511, unique anchor targets 17,113; missing targets **0**, missing anchors **0**, base-path violations **0**.
- API/search/exports: API pages 1,008 (markers 4/4); search counts {'en': 293, 'ja': 293, 'ko': 293, 'zh': 293}; sitemap 125,671 bytes, llms 29,632 bytes, llms-full 1,613,614 bytes.
- Verification result: passed=True, issues=[], warnings=2; report `investigation/verification-report.json`.
- Incremental differential and recovery: **14/14 checks passed** (9 mutation classes + 5 recovery cases).

### API semantic verification

- Compared **3,102 public symbols**, **3,136 signatures** and **3,016 documented members** on 252 English API pages against authoritative upstream MkDocs/mkdocstrings HTML.
- Missing symbols **0**; extra **0**; kind differences **0**; semantic signature differences **0**; semantic docstring differences **0**.
- Presentation/source-derived differences: 201 signature formatting, 285 docstring list/table structure, 640 extra Nift class/type signatures, 1 documented upstream truncation.
- Coverage: public symbols, classes/interfaces/dataclasses, functions/methods/overloads, parameters/defaults/annotations, returns, attributes, properties, async functions, aliases/re-exports, inherited members/bases, docstring sections, cross-references and source links.
- Method limitation: normalized signature strings and docstring section/token checks with alias normalization; this is strong regression evidence, not a formal arbitrary-code equivalence proof or type-checker run. English API pages get the object-level comparison; non-English pages are structurally verified only.

### Authored content, routes and historical anchors

- Internal verification reports **0 missing internal targets** and **0 missing internally referenced anchors** across 1,173 pages. This is distinct from historical upstream ID preservation below.
- Authored-content comparison (English): {"identical": 35, "presentation_only": 6}; unresolved: 0.
  - TS: 4 identical, 30 presentation-only, 1 intentional custom home adaptation, **0 unresolved content defects** after the raw-import `.replace(...)` fix; `authored-content-verification.json` records the refreshed review and `typescript-fix-revalidation.json` records the regression evidence.
  - Python: 35 identical, 6 presentation-only, 0 unresolved on 41 English authored routes. Non-English pages receive structural checks only.
- Historical upstream IDs: TS 44 missing across 4 routes (11 home UI/tab IDs × 4 locales; 4 heading IDs), 5,193 additive IDs. Python 1 missing (`concepts_1` in the Sandbox guide), 2,625 additive IDs; 3 translated heading-sequence warnings. These are not broken internal links/anchors.
- URL contract: exact route parity, canonical URLs, reciprocal absolute hreflang alternates, sitemap, preserved base path and single English 404 are checked by `scripts/verify.py`.

### Search, browser, serving and agent tasks

- Search: small authored corpus (32 TS / 30 Python queries; one observation per query; one no-match query per mode). Latency in evidence includes scripted synchronization waits (Nift 180 ms, Starlight 350 ms, Material 1000 ms), so ranking is primary and latency indicative; no general search-superiority claim. Nift uses a per-locale static JSON index.
- Browser/axe: Chromium covered the extended page set; Firefox/WebKit covered home/guide/API only. Two viewports (1440×900, 390×844); axe scans ran once per page in light theme (not a separate dark-theme scan). Automated checks are not a manual assistive-technology audit. Lighthouse sampled three English pages, three runs each, mobile preset with simulated throttling.
- Serving: equivalent nginx on an isolated host; caveats include root nginx, curl compression metadata not forcing Accept-Encoding, a 1 s warmup inside the cache-dropped phase, host-wide CPU including load generator, incomplete saturation drop accounting and possible null wrk decimal percentiles. Local results do not predict OpenAI hosting/CDN.
- Agent tasks: 10 scripted tasks, all passed; median tooling wait 10.64 s. Suites ran concurrently on the isolated secondary host; 9/10 tasks use `verify.py --skip-links`, accessibility appends a template probe, interrupted recovery is best effort. No live external-model cohort, token accounting or model-latency claim.

### Cache portability, CI pilot and security

- Relocated-tree checks cover no-op, one-document edit/restore, renderer-source invalidation and missing-HTML recovery at an alternate root. Cold-first-run, dependency-upgrade/older-revision caches and cross-OS portability were not separately tested.
- Non-authoritative workflow: `examples/github-actions/nift-parallel-docs.yml`; procedure/cache keys: `investigation/CI-PILOT.md`. No end-to-end CI runner cost was measured.
- Audits: 4 vulnerability entries (4 moderate, 0 high, 0 critical) representing 2 distinct transitive minimatch advisories propagated through TypeDoc/plugin build dependencies; the audit manifest was a synthetic dependency probe and is not a repository-lockfile integrity attestation; no high/critical; no known vulnerabilities in the 8 audited runtime packages; verification-only packages (beautifulsoup4/lxml) were not included in that audit run. Licence/attribution files were spot-checked, not a repository-wide legal scan. Raw audit JSON is retained in `evidence/certification/`.

### Adoption recommendation

<table><thead><tr><th>Maintenance model</th><th>Recommendation</th></tr></thead><tbody><tr><td>Human and agent collaboration</td><td>Keep upstream as authoritative publication; run a faithful-Nift parallel pilot. Agent variant remains a compact-payload experiment.</td></tr><tr><td>Agents operating under human direction</td><td>Use the faithful variant for a gated pilot with maintainer review; do not switch official publication or maintain two production variants.</td></tr><tr><td>Initial adoption</td><td>Reversible parallel CI pilot beside upstream; measure real maintainer and runner costs before cutover.</td></tr><tr><td>Immediate production replacement</td><td>Not recommended without maintainer acceptance of bespoke tooling, presentation/anchor residuals, accessibility review and real-infrastructure CI evidence.</td></tr></tbody></table>

### Known divergences

"Distinct original visual design (not a Material/mkdocstrings pixel clone); docstring parameter/returns/attributes sections render as semantic lists/tables with different layout. Python object-level API comparison is English-only (252 pages; 3,102 symbols), using normalized signature text and docstring section/token checks with documented alias normalization, not a formal equivalence proof or type-checker run; non-English pages are structurally verified only. Upstream mkdocstrings truncates InputItem.input_id default_factory once; some alias display names differ while types are equivalent; Nift adds source-derived class/type signatures. Authored English comparison: 35 identical, 6 presentation-only, 0 unresolved. Historical anchor preservation: 1 upstream ID absent (concepts_1 in Sandbox guide), 2,625 additive Nift IDs; 3 translated sandbox-guide heading-sequence warnings (ja/ko/zh). Internal verification still reports 0 broken link targets/anchors. Search uses a small 30-query authored corpus and a deterministic static index rather than Material ranking; observed UI latency includes synchronization waits (Nift 180 ms, Material 1000 ms floors in the harness). Memory headline uses sampled process-tree RSS (627.3 → 45.4 MiB); cgroup delta (609.7 → 27.4 MiB) is a cross-check; GNU-time single-process RSS (27.15 MiB) was not captured upstream and is not ratioed; browser JS heap is separate. Shared-CPU Linodes (dedicated plans denied); local serving (root nginx, cache/gzip/CPU caveats) is not a hosting prediction. Automated browser/axe coverage is limited to stated pages/viewports/light-theme scans; no manual assistive-technology sign-off. Cache portability covers relocated no-op/edit/invalidation/missing-output only; no end-to-end CI runner timing; agent-task timings ran concurrently across four suites; no live external-model cohort. Independent experiment with no OpenAI endorsement."

### Bugs found/fixed and remaining defects

Fixed: template expression leaks; Griffe docstring object-repr leak; missing `@a2a-js/sdk` optional TypeDoc peer restoring A2A types; TypeDoc table-cell Markdown/escaped angle brackets; CommonMark list interruption; TS Slug repeated-hyphen handling and JSX attribute decoding; Python overloads, aliases, documented-only members, `__init__`, inherited bases, type-parameter tables and member anchors; output stat/hash validation, `--verify-outputs`/`--repair-outputs`, cache/search corruption recovery.

Former TS raw-import defect fixed: `/extensions/twilio/` and `/guides/tracing/` render source-derived examples correctly across all four locales, with regression tests and corpus audit. TS historical home-page anchor IDs remain absent; Python retains one historical `concepts_1` heading-ID exception and three translated heading-sequence warnings. These are listed, not hidden.

### Reproduction

See README and `scripts/build.py`, `verify.py`, `verify_semantics.py`, `differential_build.py`, `agent_tasks.py`, `benchmark.py --repeats 10`. Raw logs, inventories and machine-readable comparisons are under `evidence/`; cleanup receipt is `evidence/certification/cleanup.json`; editorial corrections are `evidence/certification/editorial-corrections.json`.
## Licence and attribution

See `LICENSE`, `ATTRIBUTION.md` and `NOTICE.md`. Upstream source and documentation are MIT-licensed, Copyright © 2025 OpenAI; original notices are preserved in `LICENSE`, `upstream/LICENSE` and upstream source files. This repository's migration scripts, templates, styles, controller and reports are provided under the same MIT licence for the experiment; Nift itself is a separate project and is not vendored here. No OpenAI endorsement is implied.

## Historical campaigns

Earlier round-two figures are superseded by the certification evidence above and remain available in git history.
