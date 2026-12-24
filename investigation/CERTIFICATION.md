# Certification report — openai-agents-python-agent

Date: 24 December 2026. Independent Nift Labs certification; not an OpenAI-endorsed deployment.

## Pinned baseline and measurement boundary

- Variant: `agent`; repository commit `1c532480579c5de29636a00318921b8ae015ccab`; Nift v4.20.0 SHA-256 `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31`.
- Upstream pin: `openai/openai-agents-python@14970b205abd4c1871aa3cee77fc1fe2c87293a9` (MIT).
- Upstream lockfile hashes: `{"uv.lock": "767a582c86d2fee170c7f0c123f803ec12bf9176679aa390f1ba27aa9a01f221", "pyproject.toml": "eeb09f6e775b23da7344c21483cb10a04e70f612a99357d55113f55c22d42f69"}`.
- Hosts: two isolated shared-CPU Linode `g6-standard-6` instances in Sydney; dedicated-CPU requests were denied by account entitlement. Publication benchmarks ran sequentially on the primary host with no competing campaign workloads; serving/browser/search/portability ran on the equivalent secondary host. No dedicated-CPU claim is made.
- Timing boundaries: **cold complete** = no generated state + extraction/preparation/publication/exports; **warm full** = forced complete publication pass in an existing dependency tree; **incremental** = wrapper build/validation after edit; **development server** `scripts/dev.py` = full-page live reload, not HMR, not benchmarked; **complete CI workflow** not timed end-to-end. Dependency installation was not separately re-timed in the final campaign. `verify.py` full-gate time is measured separately (16.35 s for this variant).

## Headline results (10 observations per configuration)

| Metric | Upstream | Nift faithful | Nift agent |
|---|---:|---:|---:|
| Warm full publication median (range) | 261.61 s (252.77–270.51) | **2.52 s** (2.31–2.70) | **2.60 s** (2.28–3.48) |
| Publication speedup vs upstream | — | **103.8×** | **100.6×** |
| Routes published | 1,173 | 1,173 | 1,173 |
| Warm full sampled process-tree RSS median | 627.3 MiB | 45.4 MiB (**13.8× lower**) | 45.2 MiB |
| Warm full sampled cgroup peak delta median | 609.7 MiB | 27.4 MiB (**22.2× lower**) | 27.3 MiB |
| No-change median (10) | not supported for upstream | 0.45 s | 0.48 s |
| One-guide edit median (10) | full build | 1.26 s | 1.23 s |
| One-translation edit median (10) | full build | 1.22 s | 1.17 s |
| Cold complete measured | not re-timed in final run; round-two wall ref 257.75 s | 10.52 s | 9.56 s |

Standard median is the arithmetic mean of the two middle observations for n=10, rounded half-up for display; ranges are min–max; no confidence intervals are claimed. The earlier Nift upper-middle convention is corrected. Equivalent memory comparisons use sampled process-tree RSS (primary) and cgroup peak delta (cross-check). GNU-time single-process max RSS was captured for Nift only (cold: faithful 93.5 MiB, agent 93.8 MiB; warm: faithful 27.2 MiB, agent 27.3 MiB) and was not captured for the final upstream warm runs, so it is not used for a ratio. Browser JS heap in search is a client measurement, not build memory.

## Verification (`investigation/verification-report.json`)

- Routes: **1,173** published / 1,173 expected (missing 0, extra 0).
- Structure/metadata: 1,173 pages checked; issues: {}.
- URL contract: canonical checked 1,173; hreflang tags 3,516; canonical mismatches 0; missing hreflang 0; nonreciprocal 0; sitemap 1,172/1,172 (missing 0, extra 0); 404 present True.
- Links: 1,173 pages; **total occurrences 212,248** = local internal 175,027 + same-origin absolute 4,689 + fragment-only 18,017 + external inventoried 14,515 (not fetched); unique local destinations 2,548; anchor occurrences 20,511, unique anchor targets 17,113; missing targets **0**, missing anchors **0**, base-path violations **0**.
- API/search/exports: API pages 1,008 (markers 4/4); search counts {'en': 293, 'ja': 293, 'ko': 293, 'zh': 293}; sitemap 125,671 bytes, llms 29,632 bytes, llms-full 1,613,614 bytes.
- Verification result: passed=True, issues=[], warnings=2; report `investigation/verification-report.json`.
- Incremental differential and recovery: **14/14 checks passed** (9 mutation classes + 5 recovery cases); corrupted/partial/interrupted recovery included.

- Internal anchors: **0 missing internally referenced anchors** and **0 missing internal targets**. This is distinct from historical upstream ID preservation below.

## API semantic verification

- Compared **3,102 public symbols**, **3,136 signatures** and **3,016 documented members** on 252 English API pages against authoritative upstream MkDocs/mkdocstrings HTML.
- Missing symbols **0**; extra **0**; kind differences **0**; semantic signature differences **0**; semantic docstring differences **0**.
- Presentation/source-derived differences: 201 signature formatting, 285 docstring list/table structure, 640 extra Nift class/type signatures, 1 documented upstream truncation.
- Coverage: public symbols, classes/interfaces/dataclasses, functions/methods/overloads, parameters/defaults/annotations, returns, attributes, properties, async functions, aliases/re-exports, inherited members/bases, docstring sections, cross-references and source links.
- Method limitation: normalized signature strings and docstring section/token checks with alias normalization; this is strong regression evidence, not a formal arbitrary-code equivalence proof or type-checker run. English API pages get the object-level comparison; non-English pages are structurally verified only.

## Authored content, routes and historical anchors

- Authored-content comparison (English routes): `{"identical": 35, "presentation_only": 6}`; unresolved: 0.
- TS: 4 identical, 30 presentation-only, 1 intentional custom-home adaptation, **0 unresolved content defects** after the raw-import `.replace(...)` renderer fix (regression tests + MDX audit added). Python: 35 identical, 6 presentation-only, 0 unresolved across 41 English authored routes.
- Non-English pages: structural route/heading/link verification, not full semantic block/object comparison. Python has 3 translated sandbox-guide heading-sequence warnings; TS has no missing published routes.
- Historical upstream anchor preservation: TS 44 missing IDs across 4 routes (11 Starlight home UI/tab IDs × 4 locales; 4 heading IDs), 5,193 additive IDs. Python 1 missing ID (`concepts_1` in Sandbox guide), 2,625 additive IDs. These are historical preservation exceptions, not broken internal links.

## Search, browser, serving, tasks and operations

- Search: small authored corpus (32 TS / 30 Python queries, one observation each, one no-match query); latency includes scripted synchronization waits (Nift 180 ms, Starlight 350 ms, Material 1000 ms), so ranking metrics are primary and latency is indicative only. No general search-quality claim.
- Browser/axe: Chromium extended page set; Firefox/WebKit home/guide/API subset; two viewports 1440×900 and 390×844; axe scanned once per page in light theme only; no manual assistive-technology sign-off. Lighthouse: three English pages, three runs each, mobile preset with simulated throttling.
- Serving: equivalent nginx configurations on an isolated host; root nginx, curl gzip metadata not forcing Accept-Encoding, a 1 s warmup after cache drop, host-wide CPU including load generator, incomplete saturation-drop accounting and possible null wrk decimal percentiles are disclosed. Local results do not predict OpenAI hosting/CDN.
- Agent tasks: 10 scripted tasks, all passed; median tooling wait 10.64 s; four repository suites ran concurrently on the isolated secondary host; 9/10 tasks use `verify.py --skip-links`, accessibility is a template probe, interrupted recovery is best-effort. No live external-model cohort or token-accounting claim.
- Cache portability: relocated-tree no-op, one-document edit/restore, renderer-source invalidation and missing-HTML recovery only; no cold-first/dependency-upgrade/older-revision/cross-OS claim.
- Non-authoritative CI workflow: `examples/github-actions/nift-parallel-docs.yml`; procedure/cache keys: `investigation/CI-PILOT.md`. No end-to-end CI runner cost was measured on OpenAI infrastructure.
- Audits: 4 vulnerability entries (4 moderate, 0 high, 0 critical) representing 2 distinct transitive minimatch advisories propagated through TypeDoc/plugin build dependencies; the audit manifest was a synthetic dependency probe and is not a repository-lockfile integrity attestation; no high/critical; no known vulnerabilities in the 8 audited runtime packages; verification-only packages (beautifulsoup4/lxml) were not included in that audit run. Licence/attribution files were spot-checked, not legally reviewed.

## Adoption recommendation

<table><thead><tr><th>Maintenance model</th><th>Recommendation</th></tr></thead><tbody><tr><td>Human and agent collaboration</td><td>Keep upstream as authoritative publication; run the faithful-Nift parallel pilot. Agent variant remains a compact-payload experiment.</td></tr><tr><td>Agents operating under human direction</td><td>Use the faithful variant for a gated pilot with maintainer review; do not switch official publication or maintain two production variants.</td></tr><tr><td>Initial adoption</td><td>Reversible parallel CI pilot beside upstream; measure real maintainer and runner costs before cutover.</td></tr><tr><td>Immediate production replacement</td><td>Not recommended without maintainer acceptance of bespoke tooling, presentation/anchor residuals, accessibility review and real-infrastructure CI evidence.</td></tr></tbody></table>

## Known divergences

"Distinct original visual design (not a Material/mkdocstrings pixel clone); docstring parameter/returns/attributes sections render as semantic lists/tables with different layout. Python object-level API comparison is English-only (252 pages; 3,102 symbols), using normalized signature text and docstring section/token checks with documented alias normalization, not a formal equivalence proof or type-checker run; non-English pages are structurally verified only. Upstream mkdocstrings truncates InputItem.input_id default_factory once; some alias display names differ while types are equivalent; Nift adds source-derived class/type signatures. Authored English comparison: 35 identical, 6 presentation-only, 0 unresolved. Historical anchor preservation: 1 upstream ID absent (concepts_1 in Sandbox guide), 2,625 additive Nift IDs; 3 translated sandbox-guide heading-sequence warnings (ja/ko/zh). Internal verification still reports 0 broken link targets/anchors. Search uses a small 30-query authored corpus and a deterministic static index rather than Material ranking; observed UI latency includes synchronization waits (Nift 180 ms, Material 1000 ms floors in the harness). Memory headline uses sampled process-tree RSS (627.3 → 45.4 MiB); cgroup delta (609.7 → 27.4 MiB) is a cross-check; GNU-time single-process RSS (27.15 MiB) was not captured upstream and is not ratioed; browser JS heap is separate. Shared-CPU Linodes (dedicated plans denied); local serving (root nginx, cache/gzip/CPU caveats) is not a hosting prediction. Automated browser/axe coverage is limited to stated pages/viewports/light-theme scans; no manual assistive-technology sign-off. Cache portability covers relocated no-op/edit/invalidation/missing-output only; no end-to-end CI runner timing; agent-task timings ran concurrently across four suites; no live external-model cohort. Independent experiment with no OpenAI endorsement."

## Bugs fixed and remaining defects

Fixed: template expression leaks; Griffe docstring object-repr leak; missing optional `@a2a-js/sdk` peer restoring A2A types; TypeDoc table-cell Markdown/escaped angle brackets; CommonMark list interruption; TS repeated-hyphen slugs and JSX string-attribute decoding; Python overloads, aliases, documented-only members, `__init__`, inherited bases, type-parameter tables and member anchors; output stat/hash validation, `--verify-outputs`/`--repair-outputs`, cache/search corruption recovery.

Former raw-import rendering defects: `/extensions/twilio/` and `/guides/tracing/` now render source-derived examples correctly in all four locales with syntax highlighting, escaping, path containment and cache dependency tracking; regression tests and `scripts/audit_mdx.py` cover the corpus. Remaining limitations are historical anchor residuals and translated heading warnings listed above rather than suppressed.

## Reproduction and evidence

Run `scripts/build.py --cold`, `scripts/build.py`, `scripts/verify.py`, `scripts/differential_build.py`, `scripts/verify_semantics.py` (see `requirements-verify.txt`), `scripts/agent_tasks.py`, and `scripts/benchmark.py --repeats 10` as documented in README. Canonical evidence is retained under `evidence/certification/`; editorial corrections are recorded in `evidence/certification/editorial-corrections.json`; cleanup receipt is `evidence/certification/cleanup.json`.
