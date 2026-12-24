# Certification report — openai-agents-python-agent

Date: 24 December 2026. Independent Nift Labs certification campaign. Not an OpenAI-endorsed deployment.

## Pinned baseline

- Repository variant: `agent` at commit `9b13b3486bf2a56270ab48d5665b8f883b981699` recorded by the campaign.
- Nift v4.20.0 binary SHA-256: `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31`.
- Upstream pin: `openai/openai-agents-python@14970b205abd4c1871aa3cee77fc1fe2c87293a9` (MIT).
- Upstream lockfile hashes: `{"uv.lock": "767a582c86d2fee170c7f0c123f803ec12bf9176679aa390f1ba27aa9a01f221", "pyproject.toml": "eeb09f6e775b23da7344c21483cb10a04e70f612a99357d55113f55c22d42f69"}`.
- Measurement host: Two Linode g6-standard-6 instances in Sydney (6 shared vCPU AMD EPYC 7713, 16 GiB RAM, 320 GB SSD, Ubuntu 24.04.5 LTS, kernel 6.8.0-155-generic); Node 24.24.0, pnpm 12.29.0, Python 3.12.3, uv 0.14.0, Nift v4.20.0. Dedicated-CPU plan requests (g6-dedicated-8) were denied by account plan entitlement; allowed g6-standard-6 used consistently for all comparative publication measurements.; no competing campaign workloads during sequential measurements.

## Final measured publication results (10 measured warm repetitions)

| Metric | Upstream | Nift faithful | Nift agent |
|---|---:|---:|---:|
| Warm full median (range) | 261.61 s (252.77–270.51) | 2.60 s (2.28–3.48) | see agent repo s |
| Cold complete | 257.75 s | 9.56 s | see agent repo s |
| No-change (10) | not supported | 0.49 s (0.40–0.55) | see agent repo s |
| One guide edit (10) | full build | 1.23 s (1.15–1.37) | see agent repo s |
| Translation edit (10) | full build | 1.17 s (1.11–1.36) | see agent repo s |
| SDK docstring edit | full rebuild | 4.48 s | see agent repo s |
| SDK signature edit | full rebuild | 4.36 s | see agent repo s |
| Shared template / CSS / nav | full rebuild | 2.36 / 2.37 / 1.32 s | see agent repo |
| Add public API (then restore) | full rebuild | 4.20 s | see agent repo |

Individual warm samples (s): `[2.35, 3.48, 2.74, 2.73, 2.28, 2.56, 2.62, 2.6, 2.39, 2.6]`. Warm max RSS median: Nift GNU-time 27.3 MiB vs upstream sampled process-tree 627.2 MiB (distinct metrics; directional only). Sizes: `{"node_modules_bytes": 0, "venv_bytes": 52951521, "generated_bytes": 34126412, "contexts_bytes": 22911840, "api_cache_bytes": 6066877, "bodies_bytes": 0, "typedoc_bytes": 0, "search_bytes": 2234836, "public_bytes": 50843700, "html_pages": 1173, "intermediate_files": 1735, "css_bytes": 13428, "js_bytes": 9718}`.

### Incremental differential and recovery (`evidence/benchmarks/differential.json`)

- Mutations passed: `{"doc_edit": true, "translation_edit": true, "template_change": true, "api_docstring_edit": true, "api_signature_edit": true, "add_public_api": true, "same_mtime_doc_edit": true, "renderer_change": true, "add_then_remove_public_api": true}`
- Recovery passed: `{"corrupted_output_verify_and_repair": true, "corrupted_output_fast_path": true, "missing_output": true, "partial_cache_and_search": true, "interrupted_build": true}`

Harness compares all published output hashes (HTML, search, sitemap/llms/assets) after identical mutations between a built incremental state and a fresh clean build. It covers same-metadata edits (restored mtime), template/renderer/SDK changes, public API add/remove (stale prune), missing/corrupted outputs, partial preparation cache/search corruption and interrupted Nift builds. The wrapper fast path validates output stat metadata and self-heals mismatches; `--verify-outputs` performs content-hash verification; `--repair-outputs` verifies and repairs.

## Verification (`investigation/verification-report.json`)

- Routes: **1,173** published / 1,173 expected (missing 0, extra 0).
- Structure/metadata: 1,173 pages checked; issues: {}.
- URL contract: canonical checked 1,173; hreflang tags 3,516; canonical mismatches 0; missing hreflang 0; nonreciprocal 0; sitemap 1,172/1,172 (missing 0, extra 0); 404 present True.
- Links: 1,173 pages; **total occurrences 212,248** = local internal 175,027 + same-origin absolute 4,689 + fragment-only 18,017 + external inventoried 14,515 (not fetched); unique local destinations 2,548; anchor occurrences 20,511, unique anchor targets 17,113; missing targets **0**, missing anchors **0**, base-path violations **0**.
- API/search/exports: API pages 1,008 (markers 4/4); search counts {'en': 293, 'ja': 293, 'ko': 293, 'zh': 293}; sitemap 125,671 bytes, llms 29,632 bytes, llms-full 1,613,614 bytes.
- Verification result: passed=True, issues=[], warnings=2; report `investigation/verification-report.json`.

## API semantic verification

- Compared **3,102 symbols**, **3,136 signatures**, **3,016 documented members** against authoritative upstream MkDocs/mkdocstrings HTML.
- Missing symbols **0**; extra symbols **0**; kind differences **0**.
- Semantic signature differences **0**; semantic docstring differences **0**; upstream rendering difference **1** (documented mkdocstrings truncation of InputItem.input_id default_factory).
- Presentation-only classification: 201 signature formatting, 285 docstring parameter/table structure, 640 extra Nift class/type signatures derived from source.
- Coverage includes public symbols, classes/interfaces/dataclasses, functions/methods/overloads, parameters/defaults/annotations, returns, attributes, properties/decorators, async functions, re-exports/aliases, inherited members/bases, docstring sections/examples, cross-references and source links.
- Method limitation: comparison uses normalized signature strings and docstring section/token checks with documented alias normalization; it is strong regression evidence, not a formal arbitrary-code equivalence proof.

## Authored content and route/anchor preservation

- Authored-content semantic comparison classification (English authored routes): `{"identical": 35, "presentation_only": 6}`; unresolved differences: 0. See `evidence/certification/authored-content-verification.json`. TS residual differences are reviewed as callout-label/code-whitespace/local-asset-path presentation and the intentional custom home layout; Python English authored comparison has zero unresolved differences. Non-English locales are covered by structural verification/heading warnings, not full semantic block comparison; authored link sets are structurally verified, not semantically diffed.
- Historical upstream anchor preservation: check `evidence/certification/anchor-preservation.json`; routes match exactly. Missing/extra ID counts: 1 / 2,625; pages with missing IDs 1. Residual missing IDs are disclosed: TS home-page Starlight tab/anchor IDs (44 across four locales) and one translated Python duplicate-heading ID (`concepts_1`); Nift-only IDs are mostly `main`, fallback heading IDs (`deprecated`/`section`) and translated TOC slugs. These are not silently treated as exact anchor parity.
- URL contract: exact route parity, canonical URLs, reciprocal absolute hreflang alternates, sitemap entries, preserved base path and single English 404 page are checked by `scripts/verify.py` (new URL-contract section).

## Search quality and performance

- Upstream search index vs Nift search index sizes and per-query results are in `evidence/certification/search-eval.json`; corpus in `search-queries.json`.
- Metrics reported: top-1/top-5/top-10, MRR, observed UI latency, index metadata and client heap; corpus has 32 TS / 30 Python queries (one observation each; 4 non-English queries per locale; one no-match query per mode). Latency contains implementation-specific synchronization waits (Nift 180 ms, Starlight 350 ms, Material 1000 ms), so ranking metrics are primary and latency is indicative only.
- Nift search uses per-locale static JSON and deterministic scoring; ranking differs from Pagefind/Material and prefix matching is used for expected-route descendants. Results are reported honestly rather than claimed equal; small corpus/one-run limits statistical precision.

## Browser, accessibility and Lighthouse

- Playwright checks and axe-core scans are retained in `evidence/certification/browser.json`; Lighthouse home/guide/API runs (3 repetitions, mobile preset with simulated throttling) and underlying metrics in `evidence/certification/lighthouse.json`.
- Chromium covered the extended page set; Firefox/WebKit covered only home/guide/API. Two viewports (1440×900, 390×844) were tested; axe ran once per page in light theme only; tabs/search/theme/mobile/keyboard interactions were exercised where scripted. Headless clipboard-permission errors are recorded for Nift copy controls. Manual assistive-technology testing is not claimed; automated results are qualified accordingly and Lighthouse only samples three pages.

## Static serving

- Inspect `evidence/certification/serving.json` for equivalent-nginx wrk max throughput (one 8 s run per connection level), fixed-arrival-rate curves, mixed/single API routes, errors, bytes/response, gzip/no-gzip rateload results and warm/cache-dropped phases.
- Caveats: nginx ran as root on an isolated host; curl compression metadata did not force Accept-Encoding and is not used for gzip savings evidence; the “cold” phase dropped Linux caches but still performed a 1 s warmup against the measured URLs; CPU is host-wide and includes the load generator; dropped arrivals at saturation are not fully counted; wrk percentile parsing can be null where wrk prints decimals. No implication that Nift has a faster HTTP server; local results are not extrapolated to OpenAI's hosting/CDN. The earlier Python API-page throughput/latency contradiction is resolved by distinguishing closed-loop saturation queueing from fixed offered-load curves, with the caveats above.

## Agent maintenance productivity

- Scripted 10-task suite result: passed=True, median tooling wait 10.64 s; per-task results in `evidence/certification/agent-tasks.json`. 9/10 tasks invoke verify.py with `--skip-links`; the accessibility task appends a template probe rather than changing CSS; interrupted recovery is a best-effort scripted termination.
- Honest limitation: live external-model cohort (same model, token accounting, completion/regression/human-review rates) was not run due no separate external-model budget/authorization. The suite measures build+verify tooling latency and correctness in isolated copies, not model thinking time or token use; protocol/scripts are provided for maintainer reproduction.

## Cache portability and CI pilot

- Relocated-tree (alternate root path on the isolated second host) portability measurements: `evidence/certification/portability.json` covers no-op, one-document edit/restore, renderer-source invalidation and missing-HTML recovery. Cold-first-execution, dependency-upgrade/older-revision caches and cross-OS portability were not separately tested and are not claimed; cache keys cover lockfiles, tool versions, renderer/templates, Nift binary/config.
- Non-authoritative parallel GitHub Actions workflow: `examples/github-actions/nift-parallel-docs.yml`; procedure and cache-key guidance: `investigation/CI-PILOT.md`. It uses read-only permissions, separate artifacts and never deploys official pages.

## Security and maintainability

See `investigation/MAINTENANCE-SECURITY.md` for the full review: custom code size, replaced functionality, dependency lifecycle/lockfiles, licences/attribution, path containment, subprocess safety, Markdown/HTML trust boundaries, client escaping, search-index safety, CI permissions, publication boundaries, rollback/failure recovery and contributor procedure.

Audit summaries: npm — 4 vulnerability entries (4 moderate, 0 high, 0 critical) representing 2 distinct transitive minimatch advisories propagated through TypeDoc/plugin build dependencies; the audit manifest was a synthetic dependency probe and is not a repository-lockfile integrity attestation; no high/critical. pip — no known vulnerabilities in the 8 audited runtime packages; verification-only packages (beautifulsoup4/lxml) were not included in that audit run. Raw audit JSON retained in `evidence/certification/`. Audit scope is limited: npm audit is a build-time transitive dependency scan and pip-audit covers the runtime environment; newly added verification dependencies and a repository-wide licence scan were not separately covered. Licence/attribution files are present and were spot-checked, not legal-reviewed.

## Known divergences

"Distinct original visual design (not a Material/mkdocstrings pixel clone); API docstring parameter/returns/attributes sections render as semantic lists/tables with different layout; Nift renders explicit class/type signatures, source links, type-parameter tables and documented-only member selection; overloads/aliases/inherited members covered; upstream mkdocstrings truncates one default_factory expression in input_id; some alias display names (e.g. MCPTool vs Tool) differ while underlying types are equivalent; translated heading sequences differ from English where upstream translation content differs; canonical origin is nift-experiments.github.io; independent experiment with no OpenAI endorsement; dev server full-page live reload not HMR; bundled Mermaid runtime loads only on diagram pages. Route-level h1 IDs are added where not colliding; one translated sandbox guide page has a duplicate-heading ID warning (concepts vs concepts_1) and remains a disclosed anchor/heading residual. English authored comparison has zero unresolved differences; non-English locales are structurally verified but not full semantic block comparisons. Search latency numbers include scripted synchronization waits and are not pure engine latency."

## Bugs found and fixed during certification

Template expression leaks (`html_escape(...)` emitted literally); Griffe admonition object-representation leak into published HTML; missing `@a2a-js/sdk` optional TypeDoc peer causing A2A type loss; TypeDoc raw-HTML table cell Markdown and escaped angle brackets not rendered; lists immediately after paragraphs not parsed (CommonMark parity); Python API missing overloads, aliases/re-exports, documented dunder `__init__`, documented-only member filtering, base/inheritance display and type-parameter sections; output cache could mask externally corrupted search/output files; raw import path containment strengthened; verification now checks template/object-repr leakage, URL contract and richer link/anchor categories.

## Reproduction

See README and `scripts/verify.py`, `scripts/verify_semantics.py`, `scripts/differential_build.py`, `scripts/agent_tasks.py`, `scripts/benchmark.py`. Raw logs and machine-readable evidence are under `evidence/`.
