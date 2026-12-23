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

# Reproduce warm/incremental/mode benchmarks (temporarily edits and restores inputs)
.venv/bin/python scripts/benchmark.py
```

After an interrupted build, run `nift build --repair` once and repeat the build. Outputs are written to `public/`; serve the experimental base path `/openai-agents-python/` with a local static server/proxy that strips that prefix (for example nginx `location /openai-agents-python/ { alias /path/to/public/; }`).

## Measured results (same host, sequential)

Host: Linode `g6-standard-6` — 6 shared vCPU (AMD EPYC 7713), 16 GiB RAM, 320 GB SSD, Ubuntu 24.04.5 LTS, kernel 6.8.0-155, Sydney (`ap-southeast`), one host for all measurements; Nift v4.20.0 binary as above. Full raw JSON and logs: `evidence/benchmarks/nift-v420.json`, `evidence/benchmarks/logs/`, `evidence/baseline/`.

### Upstream baseline

| Upstream baseline metric | Measured value |
|---|---:|
| Upstream generator | MkDocs 1.6.1 + Material 9.7.7 + mkdocstrings 1.0.3 + mkdocstrings-python 2.0.3 + mkdocs-static-i18n 1.3.1 |
| Pinned commit | `14970b205abd4c1871aa3cee77fc1fe2c87293a9` |
| Published HTML routes | 1,173 |
| First documented production build | 237.22 s / 645.6 MiB peak RSS |
| Warm repeated production build | 236.92 s / 627.5 MiB peak RSS |
| Published output | 241 MiB |

- Fresh dependency install: `uv sync --all-extras --all-packages --group dev` — **4.08 s** with a clean `UV_CACHE_DIR`, peak RSS **149.9 MiB**, 957M .venv (du).
- SDK compilation before publication: not required by upstream MkDocs/mkdocstrings, which inspect Python source directly.

Full upstream reproduction commands: `UV_FROZEN=1 UV_PYTHON=3.14 uv sync --all-extras --all-packages --group dev && UV_FROZEN=1 UV_PYTHON=3.14 make build-docs`. Baseline logs are preserved (gzip) under `evidence/baseline/logs/`. The first and warm builds are both reported; Python documentation inspects source directly without a separate compilation stage.

### Nift migration

| Scenario (complete source-to-publication wall time unless noted) | Agent Nift result |
|---|---:|
| Cold clean build (`scripts/build.py --cold`) | 14.88 s / 96.89 MiB |
| Warm full build (`--full`), 3 runs | median **2.85 s** (2.83–2.86), RSS 61.38 MiB |
| No-change incremental build, 3 runs | median **1.61 s** (1.54–1.67), RSS 61.38 MiB |
| Single Markdown edit | 1.71 s, 1 page rebuilt |
| Single translation edit | 1.67 s, 1 page rebuilt |
| Shared template edit | 2.77 s, 1173 pages rebuilt |
| Shared CSS edit | 2.94 s, 1173 pages rebuilt |
| Shared navigation edit | 1.98 s, 294 pages rebuilt |
| SDK docstring edit → API reference | 7.27 s, 56 HTML pages changed |
| SDK signature/interface edit → API reference | 7.21 s, 56 HTML pages changed |
| Add public API (then remove) | 7.16 s; route delta 0; restored routes 1173 |
| Interrupted `nift build --all` recovery | repair 1.49 s + recovery build 1.7 s; marker verified=True |


Incremental mode comparison (complete build.py wall time; all outputs verified):

| Mode | Doc edit (s) | Translation edit (s) | Rebuilt pages |
|---|---:|---:|---:|
| modified | 1.6 | 2.04 | 1 / 1 |
| hash | 1.69 | 1.77 | 1 / 1 |
| hybrid | 1.72 | 1.69 | 1 / 1 |

Nift `hash` mode is the recommended production configuration and is committed in `.nift/config.json`: content-hash invalidation is deterministic under same-second edits and checkout/cache restoration, with a small measured overhead over `modified`. All three modes produced correct outputs and rebuilt the expected single page in these tests. A relocated-copy test (copying `.nift` and `generated` state to a new root path and running `nift build` with preparation skipped) produced all 1,173 HTML files with 0.14 s no-op wall time, confirming cache portability across roots on the same host. Full cross-host/OS cache portability was not tested.

### Footprint

| Footprint | Value |
|---|---:|
| Nift Python virtualenv | 54.6 MB apparent |
| Prepared contexts (`generated/data/routes`) | 26.16 MB |
| API cache (`generated/api` / `generated/typedoc`) | 9.65 MB |
| Browser search indexes | 2.67 MB total |
| Published output | 50.32 MB |
| Stylesheet / JavaScript delivered | 11.7 KB / 7.1 KB |
| Intermediate files | 1,442 |


The Nift footprint is ~55 MB of Python packages vs a 957 MiB upstream virtualenv and 241 MiB MkDocs site; the remaining packages are Markdown rendering and Griffe inspection. Neither migration claims to eliminate the SDK's own development dependencies.

## Verification summary

`scripts/verify.py` (report: `investigation/verification-report.json`) passed for this repository:

- Exact route parity with the pinned upstream inventory (1,173 HTML files).
- One `h1` per page, title, non-empty description, canonical, language, viewport, no duplicate IDs, no unresolved Nift/placeholder tokens, no missing local assets.
- Internal links and anchors checked across all pages (179,140 links checked; 0 missing targets, 0 missing anchors in the final run).
- API reference markers/signatures/docstrings verified; API route counts 252 per locale.
- 4 locale search indexes contain all pages and respond to sample queries (`Runner` / localized terms); translated pages are included in per-locale indexes (deliberate improvement over upstream English-only search).
- Machine-readable exports present: `sitemap.xml`, `llms.txt`, `llms-full.txt`.

Residual warnings are recorded, not hidden: 3 translated Python pages have heading anchor mismatches inherited from upstream translations, and 48 very short reference pages are valid module stubs. See `investigation/KNOWN-DIVERGENCES.md` and `investigation/verification-report.json`.

## Limitations, feature parity and independence

- This is an independent evaluation, not an official OpenAI documentation deployment. It uses an origin under `nift-experiments.github.io` for canonical URLs while preserving the upstream base path; it does not claim ownership of OpenAI trademarks or documentation.
- The visual design is intentionally distinct from MkDocs Material; component behaviour (tabs, code copy, accessible search dialog, theme toggle, language switching, responsive navigation, previous/next, heading anchors, admonitions/details, tables, code highlighting) is preserved.
- Mermaid diagrams are preserved as `<pre class="mermaid">` source blocks; no Mermaid runtime is bundled, and interactive code annotations from Material are not reproduced. Python code examples use Pygments highlighting without Material line-span annotation widgets.
- Search uses a lightweight static JSON index and deterministic scoring rather than MkDocs Material search; relevance/ranking is not identical. API reference formatting is distinct from MkDocs Material, though public symbol coverage, ids, signatures, annotations, docstrings and inherited members are verified.
- Benchmarks are sequential measurements on one shared-CPU Linode; upstream baselines have two docs-build runs each, Nift warm/no-op scenarios have three runs, and destructive incremental scenarios are single measured runs with restored inputs. No statistical generalisation beyond this host/cohort is claimed.
- `upstream/` is a pinned source snapshot for reproducible extraction and incremental experiments; upstream's own workflow documents (`AGENTS.md`, `CLAUDE.md`, etc.) remain reference material only and do not govern this experiment.

## Agent maintenance

See `investigation/AGENT-MAINTENANCE.md` for controlled maintenance tasks (document edit, translation, navigation, shared template/CSS, SDK docstring/signature/public-API changes), files touched, feedback times, validation and limitations, plus `scripts/benchmark.py` for reproduction.

## Licence and attribution

See `LICENSE`, `ATTRIBUTION.md` and `NOTICE.md`. Upstream source and documentation are MIT-licensed, Copyright © 2025 OpenAI; original notices are preserved in `LICENSE`, `upstream/LICENSE` and upstream source files. This repository's migration scripts, templates, styles, controller and reports are provided under the same MIT licence for the experiment; Nift itself is a separate project and is not vendored here. No OpenAI endorsement is implied.
