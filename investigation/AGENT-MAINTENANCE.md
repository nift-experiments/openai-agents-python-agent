# Agent maintenance experience

## Controlled tasks and results

Performed by **opencode / deepseek-v4.1-flash** in a single autonomous session using the repository scripts, on the same Linode host. Each task was executed as a controlled edit to the pinned source/template/asset, followed by the normal complete `scripts/build.py` pipeline and automatic verification (marker presence, route delta, stale output removal and restoration to pristine state). Raw timings are in `evidence/benchmarks/nift-v420.json`; logs in `evidence/benchmarks/logs/`.

| Maintenance task | Files touched | Complete feedback time | Validation | Rebuilt pages |
|---|---|---:|---|---:|
| Add a paragraph to an authored English guide | `upstream/docs/agents.md` | 1.71 s | Marker in published page; restored | 1 |
| Edit one translation | `upstream/docs/zh/agents.md` | 1.67 s | Marker in `zh` page only; restored | 1 |
| Change shared navigation label | `upstream/docs/mkdocs.yml` | 1.98 s | Marker in page sidebar; restored | 294 |
| Change shared template | `templates/page.html` | 2.77 s | Marker in output; restored | 1173 |
| Change shared CSS | `public/assets/site.css` | 2.94 s | Asset version changed in HTML; restored | 1173 |
| Correct/document an API docstring | `upstream/src/agents/agent.py` | 7.27 s | Marker in API page; restored | 56 |
| Change a public signature/type | `upstream/src/agents/agent.py` | 7.21 s | New signature in API page; restored | 56 |
| Add a public API (then remove) | `upstream/src/agents/agent_output.py` | 7.16 s | New route delta 0; after restore routes 1173; restored clean=True | 48 |
| Interrupted build recovery | pending build then terminate | repair 1.49 s + 1.7 s | Marker verified; True | — |

## Observations

- **Files requiring modification:** ordinary content edits touch one authored source file; translations stay in the same locale path; API docs require only editing the SDK source (plus, for Python modules with `__all__`, exporting the symbol if it is a new module-level function); navigation/CSS/template are single shared files. There is no second generated-markdown copy to update.
- **Generated files:** `generated/`, `.nift/tracked.json`, `public/*.html` and search indexes are regenerated; contributors never hand-edit them. Nift-only generation (excluding preparation when no input changed) was ~0.1–1.3 s in the portability/no-op checks, and the complete pipeline was 1.71 s for page edits.
- **Validation:** `scripts/verify.py` provides a one-command gate (~7 s) covering routes, metadata, headings, internal links/anchors, API markers, search, locale coverage and exports. `scripts/benchmark.py` reruns the destructive scenarios with restoration assertions.
- **Dependencies/tools:** an agent needs Nift v4.20.0 plus Python; TypeScript additionally needs Node/npm, TypeDoc and pinned type shims; Python needs Griffe/Markdown/Pygments. No Astro/MkDocs/Material runtime is needed to publish.
- **Reliability:** all measured edits produced the expected update; API additions/removals restored exact route counts; interrupted build recovered via `nift build --repair`. Inherited-member propagation (Python 56 pages) and package-group TypeDoc regeneration (TS 12–15 s) are the main areas where feedback is broader/slower than one might expect.
- **Limitations:** one model, one session, single edit per task; no multi-agent comparison, no token-budget accounting, no human timed comparison and no exhaustive browser test. A Pygments/TypeDoc warning or undetected malformed authored MDX can still require build-log inspection. These observations are not a general ranking of agent frameworks.

## Recommendations for agent-maintained docs

- Keep authored sources as the single truth; expose one `build` command and one `verify` command; keep extraction caches hash-based with explicit stale-page pruning.
- Prefer `hash` incremental mode for deterministic correctness; use Nift's `--repair` after interruption.
- For SDK-documentation changes, edit the SDK source and verify the generated API page plus inherited/cross-referenced pages; for TypeScript, budget 10–15 s for TypeDoc extraction.
- Use stable canonical heading ids/metadata for translations and verify links/anchors after SDK renames.
