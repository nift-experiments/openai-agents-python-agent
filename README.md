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
- **Multilingual:** locales `en`, `ja`, `ko`, `zh`. One localized document edit rebuilds only that locale page. A shared navigation label edit rebuilt only the English locale pages in the measured test (294 pages). Translation heading identifiers and aliases are preserved.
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

# Reproduce warm/incremental/mode benchmarks (temporarily edits and restores inputs; repeats 3)
.venv/bin/python scripts/dev.py                # dev server + automatic live reload (not HMR)
.venv/bin/python scripts/benchmark.py
```

After an interrupted build, run `nift build --repair` once and repeat the build. Outputs are written to `public/`; serve the experimental base path `/openai-agents-python/` with a local static server/proxy that strips that prefix (for example nginx `location /openai-agents-python/ { alias /path/to/public/; }`).

## Measured results (certification campaign, 2026-12-24)

Host: Linode `g6-standard-6` (6 shared vCPU, 16 GiB RAM, 320 GB SSD, Ubuntu 24.04.5 LTS, Sydney); dedicated-CPU plan requests were denied by account entitlement and documented in `evidence/PROVISIONING.md`. Publication benchmarks ran sequentially on the primary host with no competing campaign workloads; isolated serving/browser/search/portability measurements ran on an equivalent secondary host. Raw JSON/logs and individual observations are in `evidence/benchmarks/certification.json` and `evidence/certification/`.

| Scenario | Upstream | Nift faithful | Nift agent |
|---|---:|---:|---:|
| Warm full publication (10 measured, median) | 261.61 s (252.77–270.51) | 2.52 s (2.31–2.70) | 2.60 s (2.28–3.48) |
| Cold complete (upstream round-two reference; Nift measured) | 257.75 s | 9.56 s | see certification |
| No-change incremental (10) | not supported | 0.49 s | see certification |
| One guide edit (10) | full build | 1.23 s | see certification |
| One translation edit (10) | full build | 1.17 s | see certification |
| SDK docstring / signature edit | full rebuild | 4.48 / 4.36 s | see certification |
| Warm full max RSS median (upstream sampled process-tree; Nift GNU-time; distinct metrics) | 627.2 MiB | 27.3 MiB | see certification |

Upstream warm measurements are ten fresh sequential observations (the historical two-warm/one-cold mislabel is reconciled in `investigation/CERTIFICATION.md` and the lab report). Median warm ratio: **100.6×** for the faithful python migration on this host/corpus.

### Verification summary

- Routes: **1,173** published / 1,173 expected (missing 0, extra 0).
- Structure/metadata: 1,173 pages checked; issues: {}.
- URL contract: canonical checked 1,173; hreflang tags 3,516; canonical mismatches 0; missing hreflang 0; nonreciprocal 0; sitemap 1,172/1,172 (missing 0, extra 0); 404 present True.
- Links: 1,173 pages; **total occurrences 212,248** = local internal 175,027 + same-origin absolute 4,689 + fragment-only 18,017 + external inventoried 14,515 (not fetched); unique local destinations 2,548; anchor occurrences 20,511, unique anchor targets 17,113; missing targets **0**, missing anchors **0**, base-path violations **0**.
- API/search/exports: API pages 1,008 (markers 4/4); search counts {'en': 293, 'ja': 293, 'ko': 293, 'zh': 293}; sitemap 125,671 bytes, llms 29,632 bytes, llms-full 1,613,614 bytes.
- Verification result: passed=True, issues=[], warnings=2; report `investigation/verification-report.json`.

### API semantic verification

- Compared **3,102 symbols**, **3,136 signatures**, **3,016 documented members** against authoritative upstream MkDocs/mkdocstrings HTML.
- Missing symbols **0**; extra symbols **0**; kind differences **0**.
- Semantic signature differences **0**; semantic docstring differences **0**; upstream rendering difference **1** (documented mkdocstrings truncation of InputItem.input_id default_factory).
- Presentation-only classification: 201 signature formatting, 285 docstring parameter/table structure, 640 extra Nift class/type signatures derived from source.
- Coverage includes public symbols, classes/interfaces/dataclasses, functions/methods/overloads, parameters/defaults/annotations, returns, attributes, properties/decorators, async functions, re-exports/aliases, inherited members/bases, docstring sections/examples, cross-references and source links.
- Method limitation: comparison uses normalized signature strings and docstring section/token checks with documented alias normalization; it is strong regression evidence, not a formal arbitrary-code equivalence proof.

### Certification evidence and limitations

- Full certification report: `investigation/CERTIFICATION.md`.
- Evidence: `evidence/certification/` (semantic inventories/comparisons, authored-content/anchor verification, search corpus/results, browser/axe/Lighthouse JSON, serving/compression/cache JSON, differential/agent-task results, portability, audits, CI pilot).
- Independent review response and acceptance gates are recorded in the lab report and `evidence/certification/reviews.json`.
- Limitations: distinct visual/presentation design (not pixel parity); search ranking differs; upstream TypeDoc/mkdocstrings presentation quirks documented; live external-model productivity cohort not run (scripted task suite only); local serving measurements do not predict OpenAI hosting/CDN; manual screen-reader testing not claimed; raw HTML/Markdown trust and pymdown snippet paths require trusted contributors or additional sandboxing.
- Residual warnings: translated heading sequence differences (inspected/classified in evidence); very short API stub pages match upstream reference coverage.

### Agent maintenance and CI

- Task suite (scripted, isolated copies): `evidence/certification/agent-tasks.json`; median tooling wait 10.64 s; all tasks passed True.
- CI parity workflow (non-authoritative): `examples/github-actions/nift-parallel-docs.yml`, documented in `investigation/CI-PILOT.md`.
- Wrapper validation/recovery: `scripts/build.py --verify-outputs` / `--repair-outputs`; differential harness `scripts/differential_build.py`; semantic gate `scripts/verify_semantics.py`.

## Licence and attribution

See `LICENSE`, `ATTRIBUTION.md` and `NOTICE.md`. Upstream source and documentation are MIT-licensed, Copyright © 2025 OpenAI; original notices are preserved in `LICENSE`, `upstream/LICENSE` and upstream source files. This repository's migration scripts, templates, styles, controller and reports are provided under the same MIT licence for the experiment; Nift itself is a separate project and is not vendored here. No OpenAI endorsement is implied.

## Round-two optimisations and evidence

Round-two reduces the complete production and incremental pipelines while retaining exact route parity (1,173 HTML pages):

- **Build pipeline:** preparation runs in-process (no phase subprocesses); TypeDoc declaration emit / Griffe extraction and page rendering are incremental and parallelised; search/exports/plaintext caches update only changed locales/pages; Nift skips unchanged output via a fingerprinted skip marker. Recommended incremental mode remains `hash`.
- **Measured (same Linode, repeated):** cold 9.71 s / 105.6 MiB max RSS; warm full median 1.86 s (1.86, 1.83, 1.87) / 23.8 MiB; no-change median 0.26 s; one-guide edit median 0.84 s (1 page); translation 0.83 s; SDK docstring/signature edit 3.92 / 3.90 s (16 HTML pages); upstream warm median 236.91 s / 626 MiB.
- **Functional parity/browser:** Playwright desktop/tablet/mobile checks, 0 console errors, 0 page-width overflow, 0 axe-core violations on sampled pages; Lighthouse home/guide scores 100/100/100/100 / 100/100/100/100 (performance/accessibility/best-practices/SEO).
- **Dev/serving/portability:** `scripts/dev.py` starts in 0.77 s and delivers edits in 1.11 s via automatic full-page live reload (not HMR); nginx wrk home throughput 56656 req/s vs upstream 31879; relocated cross-machine no-op 0.62 s with 0 changed HTML.
- **Evidence:** `evidence/benchmarks/nift-v420.json`, `evidence/benchmarks/round2-suite.json`, `evidence/benchmarks/logs/`, `investigation/verification-report.json`, `investigation/OPTIMISATION.md`.
