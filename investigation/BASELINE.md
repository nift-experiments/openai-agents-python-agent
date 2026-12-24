# BASELINE.md — frozen upstream baseline

## Upstream reference

- Repository: https://github.com/openai/openai-agents-python
- Exact commit: `14970b205abd4c1871aa3cee77fc1fe2c87293a9`
- Source directory: `upstream/` (pinned snapshot of the repository source, documentation, lockfiles and licences)
- Generator: MkDocs 1.6.1 + Material 9.7.7 + mkdocstrings 1.0.3 + mkdocstrings-python 2.0.3 + mkdocs-static-i18n 1.3.1
- Licence: MIT (Copyright © 2025 OpenAI; preserved)
- Nift: v4.20.0 official Linux binary, SHA-256 `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31` (unchanged; no Nift core modifications)
- Runtime: Python 3.12.3 (migration venv), uv 0.14.0 / CPython 3.14.11 (upstream baseline), Ubuntu 24.04.5 LTS, kernel 6.8.0-155-generic

## Source model

- **Authored** sources preserved under `upstream/docs/`:
  - TypeScript: Markdown/MDX + frontmatter under `upstream/docs/src/content/docs/` (140 authored documents: 35 English + 35 each ja/ko/zh), MDX component imports and raw example imports, plus SDK package sources under `upstream/packages/*/src` for TypeDoc.
  - Python: Markdown + frontmatter under `upstream/docs/` (41 English + 41 each ja/ko/zh authored guides, plus 252 API reference stubs under `upstream/docs/ref/`) and SDK package sources under `upstream/src/agents`.
- Original upstream source is never rewritten to make Nift processing easier; compatibility adapters run at preparation time.

## Complete production pipeline

1. Dependency installation (`uv sync --all-extras --all-packages --group dev`).
2. No separate SDK compilation; MkDocs + mkdocstrings inspect `src/agents` directly.
2. Reference/stub generation and content preparation:
   - TypeScript: TypeDoc (7 entry configurations in 5 incremental package groups) emits Markdown API reference; Astro Starlight builds authored MDX and API pages.
   - Python: `docs/scripts/translate_docs.py --mode check-models` (offline consistency check) + `docs/scripts/generate_ref_files.py` + MkDocs with mkdocstrings and mkdocs-static-i18n.
3. Publication: `make build-docs` writes `site/` (1,173 HTML pages, search index, llms.txt, sitemap).
4. Migration-complete pipeline: dependency install (once) → pinned source snapshot → Griffe extraction + Markdown rendering + Nift page rendering + assets + search indexes + sitemap/llms exports. `scripts/build.py` measures each stage and writes `generated/build-report.json`.

## Frozen reference output

- Upstream route inventory: `baseline/routes.txt` (captured from the upstream production build of the pinned commit; no upstream HTML is consumed by normal Nift builds).
- Upstream baseline logs: `evidence/baseline/logs/` (gzip) and summary `evidence/baseline/summary.json`.
- Migration output: `public/` (generated; HTML/search/exports ignored by git; authored CSS/JS/favicon and copied images are static assets).

## Upstream determinism

- Semantic deterministic across runs; generated HTML contains timestamps/ids/order that are not byte-identical between upstream builds (Astro/Pagefind and MkDocs warnings/ordering), while route inventory, authored text, examples, API symbol set and heading identifiers are stable. Nift outputs are deterministic for a fixed input snapshot and renderer version.

## Baseline measurements (historical round-one/two baseline; superseded by the final 10-run certification in README/CERTIFICATION)

| Upstream baseline metric | Measured value |
|---|---:|
| Upstream generator | MkDocs 1.6.1 + Material 9.7.7 + mkdocstrings 1.0.3 + mkdocstrings-python 2.0.3 + mkdocs-static-i18n 1.3.1 |
| Pinned commit | `14970b205abd4c1871aa3cee77fc1fe2c87293a9` |
| Published HTML routes | 1,173 |
| First documented production build | 257.749 s / 645.6 MiB peak RSS |
| Warm repeated production build | 236.91 s / 626.2 MiB peak RSS |
| Published output | 241 MiB |

- Fresh dependency install: `uv sync --all-extras --all-packages --group dev` — **4.08 s** with a clean `UV_CACHE_DIR`, peak RSS **149.9 MiB**, 957M .venv (du).
- SDK compilation before publication: not required by upstream MkDocs/mkdocstrings, which inspect Python source directly.

Upstream baseline commands and full logs are retained; the published upstream documentation build was not disadvantaged by excluding its required SDK compile step or reference generation. Network/registry caches: Python fresh install measured with a clean `UV_CACHE_DIR`; TypeScript install measured on the clean clone with the host's package-manager cache state recorded in logs.

## Source-change dependency model

- TypeScript: `upstream/packages/<group>` + dependent re-export packages are hashed per API group; changed groups emit declarations and rerun TypeDoc into `generated/typedoc/`, comparing output hashes to update only affected API pages and remove stale ones. Authored MDX files hash source + local imported snippet/image files; canonical heading IDs are derived from English source headings plus `canonicalHeadingIds` metadata.
- Python: `upstream/src/agents/**/*.py` and `upstream/docs/ref/**/*.md` are hashed. Griffe loads the pinned package, builds the cross-reference map including aliases/inheritance, and tracks each reference page's source-file dependencies; only pages whose stub/dependency/cross-reference mapping changed are re-rendered. Guide pages track the cross-reference symbols they use.

## Measured migration results (historical baseline; final certification is in README/CERTIFICATION)

See `README.md`, `evidence/benchmarks/nift-v420.json`, `evidence/benchmarks/logs/`, and `investigation/verification-report.json`.
