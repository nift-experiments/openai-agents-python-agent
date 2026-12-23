# EXTERNAL-INPUTS.md

## Pinned inputs

| Input | Revision / value |
|---|---|
| Upstream repository | https://github.com/openai/openai-agents-python |
| Upstream commit | `14970b205abd4c1871aa3cee77fc1fe2c87293a9` |
| Upstream licence | MIT, Copyright (c) 2025 OpenAI |
| Source snapshot | `upstream/` (copied from pinned commit; no live network access during build) |
| Lockfiles | `upstream/uv.lock`, `upstream/pyproject.toml` |
| Nift binary | v4.20.0, Linux x86_64, SHA-256 `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31` |
| Toolchain | Python 3.12.3 migration venv; Python-Markdown 3.10.2, pymdown-extensions 12.1, PyYAML 6.0.3, Pygments 2.21.1, Griffe 2.5.0 |

## Generated inputs

- TypeDoc output is regenerated from `upstream/packages/*/src` and `upstream/package.json` via `scripts/extract_api.mjs`; declarations are emitted into `upstream/packages/*/dist` by the pinned TypeScript compiler before extraction. No pre-generated API Markdown or Astro HTML is required.
- Python API reference bodies are regenerated from `upstream/src/agents` and `upstream/docs/ref` stubs via `scripts/extract_api.py`; no MkDocs HTML, mkdocstrings HTML or pre-rendered reference content is required.
- Upstream documentation images are copied from `upstream/docs/src/assets/images` at build time.
- Search indexes, sitemap and llms exports are generated from prepared Nift contexts/search records.

## Network

Normal builds are offline with respect to documentation sources and do not fetch upstream APIs, pages, translations or assets. Dependency installation is the only network step and is recorded separately in `evidence/baseline/summary.json`. No paid translation API is called; committed translations are preserved and edited only during the explicit translation-edit test (restored afterwards).
